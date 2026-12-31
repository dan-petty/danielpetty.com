"""FastAPI application for the personal event stream and ActivityPub actor."""

import asyncio
import logging
import secrets
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated

import anyio
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Security
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from prometheus_client import start_http_server
from sse_starlette import EventSourceResponse
from sse_starlette.event import ServerSentEvent

from src import metrics
from src.activitypub import (
    build_actor,
    build_create_activity,
    build_nodeinfo,
    build_note,
    build_outbox,
    build_webfinger,
)
from src.db import ActivityStore
from src.harvester import ActivityHarvester
from src.models import ActivityItem, NoteCreateRequest
from src.security import ContentSecurityPolicyMiddleware
from src.settings import Settings
from src.static_assets import STATIC_DIR, StaticCacheControlMiddleware, static_version

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("event-stream")

# Settings from the environment. A missing APP_DOMAIN or a value that is not
# valid stops the start here, before the app publishes a URL.
settings = Settings()
DOMAIN = settings.APP_DOMAIN
ACTOR = settings.ACTOR_NAME
DISPLAY_NAME = settings.DISPLAY_NAME
SUMMARY = settings.SUMMARY
GITHUB_USER = settings.GITHUB_USERNAME
PIXELFED_URL = settings.PIXELFED_URL
BLOG_RSS = [str(url) for url in settings.BLOG_RSS_URLS]
HARVEST_INTERVAL = settings.HARVEST_INTERVAL_SECONDS
DB_PATH = settings.EVENT_DB_PATH
NOTE_API_KEY = settings.NOTE_API_KEY
METRICS_PORT = settings.METRICS_PORT
SITE_URL = str(settings.SITE_URL or f"https://{DOMAIN}/")
FEED_URL = str(settings.FEED_URL or f"https://{DOMAIN}/feed.json")

# /feed.json is for anonymous readers, so it is an allow list of public work.
FEED_TYPES = ("pr-merged", "release")
FEED_LIMIT = 50
# The name of a repository that becomes private leaves the feed after this time.
FEED_MAX_AGE = timedelta(days=14)
# The data is public and the route reads no cookie, so each origin can read it.
FEED_HEADERS = {
    "Cache-Control": "public, max-age=300",
    "Access-Control-Allow-Origin": "*",
}

# The Cloudflare edge stops a proxied request that sends no data for 125 s, so an idle
# stream sends an event named `ping` each STREAM_PING_SECONDS.
STREAM_PING_SECONDS = 15
STREAM_POLL_SECONDS = 10.0
STREAM_BATCH = 100
# Less than the --timeout-graceful-shutdown of uvicorn in the Dockerfile.
STREAM_SHUTDOWN_GRACE_SECONDS = 5
READY_TIMEOUT_SECONDS = 1.0

store = ActivityStore(DB_PATH)
harvester = ActivityHarvester(
    store, GITHUB_USER, settings.GITHUB_TOKEN.get_secret_value(), BLOG_RSS
)


async def _background_harvest_loop() -> None:
    """Run periodic harvesting loop in background."""
    logger.info("Starting background activity harvester loop (interval=%ds)...", HARVEST_INTERVAL)
    while True:
        try:
            results = await harvester.run_once()
            logger.info("Harvester completed run: %s", results)
        except Exception as exc:  # noqa: BLE001 - background daemon must catch unexpected exceptions to prevent loop exit
            logger.error("Error during background harvest: %s", exc)
        await asyncio.sleep(HARVEST_INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Application startup and shutdown management.

    The Prometheus listener serves the metrics on METRICS_PORT, not on the app
    port. The proxy sends each path of the app port to the app, so a /metrics
    route there would be public.
    """
    await store.initialize()
    logger.info("Activity database initialized at %s", DB_PATH)
    metrics_server, metrics_thread = start_http_server(METRICS_PORT)
    logger.info("Metrics listener started on port %d", METRICS_PORT)
    harvest_task = asyncio.create_task(_background_harvest_loop())
    yield
    harvest_task.cancel()
    try:
        await harvest_task
    except asyncio.CancelledError:
        pass
    logger.info("Background harvester terminated cleanly.")
    # shutdown() waits until the serve loop of the listener thread ends.
    await asyncio.to_thread(metrics_server.shutdown)
    metrics_server.server_close()
    metrics_thread.join()
    logger.info("Metrics listener stopped.")


app = FastAPI(
    title=f"{DOMAIN} Event Stream",
    description="Personal public internet activity stream and ActivityPub actor",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(ContentSecurityPolicyMiddleware)
app.add_middleware(StaticCacheControlMiddleware)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Jinja2 escapes each value in a .html template, so text from a setting or a
# note cannot become markup. The templates have no inline script or style.
TEMPLATES_DIR = Path(__file__).parent / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# The version comes from the static files of this image, so a static change
# gives each template link a new address with no person step.
templates.env.globals["static_version"] = static_version()


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    """Liveness probe. It does no I/O, so a slow store does not cause a restart."""
    return {"status": "ok"}


@app.get("/readyz")
async def readyz() -> JSONResponse:
    """Readiness probe. The store must answer one short query in READY_TIMEOUT_SECONDS."""
    try:
        async with asyncio.timeout(READY_TIMEOUT_SECONDS):
            await store.check(timeout=READY_TIMEOUT_SECONDS)
    except (sqlite3.Error, TimeoutError) as exc:
        logger.warning("Readiness check failed: %s", exc)
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return JSONResponse({"status": "ready"})


@app.get("/.well-known/webfinger")
async def webfinger(resource: str = Query(...)) -> JSONResponse:
    """RFC 7033 WebFinger endpoint."""
    expected = f"acct:{ACTOR}@{DOMAIN}"
    target = resource.strip().lower()
    if target not in (expected.lower(), f"acct:{ACTOR}", f"https://{DOMAIN}/users/{ACTOR}".lower()):
        raise HTTPException(status_code=404, detail="Actor not found")

    jrd = build_webfinger(DOMAIN, ACTOR)
    return JSONResponse(content=jrd.model_dump(exclude_none=True), media_type="application/jrd+json")


@app.get("/.well-known/nodeinfo")
async def nodeinfo_discovery() -> JSONResponse:
    """NodeInfo discovery endpoint."""
    return JSONResponse(
        content={
            "links": [
                {
                    "rel": "http://nodeinfo.diaspora.software/ns/schema/2.0",
                    "href": f"https://{DOMAIN}/nodeinfo/2.0",
                }
            ]
        }
    )


@app.get("/nodeinfo/2.0")
async def nodeinfo_endpoint() -> JSONResponse:
    """NodeInfo 2.0 protocol endpoint."""
    return JSONResponse(content=build_nodeinfo(DOMAIN))


@app.get("/users/{actor_name}")
async def get_actor(actor_name: str) -> JSONResponse:
    """ActivityPub Person Actor endpoint."""
    if actor_name.lower() != ACTOR.lower():
        raise HTTPException(status_code=404, detail="Actor not found")
    data = build_actor(DOMAIN, ACTOR, DISPLAY_NAME, SUMMARY)
    return JSONResponse(content=data, media_type="application/activity+json")


@app.get("/users/{actor_name}/outbox")
async def get_outbox(actor_name: str, limit: int = Query(50, ge=1, le=100)) -> JSONResponse:
    """ActivityStreams 2.0 OrderedCollection outbox."""
    if actor_name.lower() != ACTOR.lower():
        raise HTTPException(status_code=404, detail="Actor not found")
    items = await store.get_recent(limit=limit)
    total = await store.count()
    data = build_outbox(DOMAIN, ACTOR, items, total)
    return JSONResponse(content=data, media_type="application/activity+json")


async def _get_item_or_404(item_id: str) -> ActivityItem:
    """Return the stored item with this id, or raise 404."""
    item = await store.get_by_id(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    return item


@app.get("/objects/{item_id}")
async def get_object(item_id: str) -> JSONResponse:
    """ActivityStreams Note at the id that the outbox gives each object."""
    item = await _get_item_or_404(item_id)
    data = build_note(DOMAIN, ACTOR, item)
    return JSONResponse(content=data, media_type="application/activity+json")


@app.get("/activities/{item_id}")
async def get_activity(item_id: str) -> JSONResponse:
    """ActivityStreams Create activity at the id that the outbox gives each activity."""
    item = await _get_item_or_404(item_id)
    data = build_create_activity(DOMAIN, ACTOR, item)
    return JSONResponse(content=data, media_type="application/activity+json")


@app.get("/notes/{item_id}", response_class=HTMLResponse)
async def get_note_page(request: Request, item_id: str) -> HTMLResponse:
    """HTML page at the url of a note. Only notes have a url on this domain.

    The `id` of the Note gives the ActivityStreams form at /objects/<id>. The
    alternate link of the page lets a Fediverse server that loads the page
    find the Note object.
    """
    item = await _get_item_or_404(item_id)
    if item.source != "note":
        raise HTTPException(status_code=404, detail="Note not found")
    note_id = build_note(DOMAIN, ACTOR, item)["id"]
    return templates.TemplateResponse(request, "note.html", {"item": item, "note_id": note_id})


@app.get("/api/activities")
async def list_activities(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[ActivityItem]:
    """Retrieve normalized recent activities in JSON format."""
    return await store.get_recent(limit=limit, offset=offset)


@app.get("/feed.json")
async def json_feed() -> JSONResponse:
    """Give the recent merged pull requests and releases in JSON Feed v1.1 format.

    An item shows no stored content and no time of day. JSON Feed 1.1 requires
    a content field in each item, so content_text repeats the title.
    """
    since = (datetime.now(UTC) - FEED_MAX_AGE).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = await store.get_github_work(FEED_TYPES, since, FEED_LIMIT)
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": f"{DISPLAY_NAME} — Personal Activity Stream",
        "home_page_url": SITE_URL,
        "feed_url": FEED_URL,
        "description": SUMMARY,
        "items": [
            {
                "id": item.id,
                "url": item.url,
                "title": item.title,
                "content_text": item.title,
                "date_published": f"{item.published_at[:10]}T00:00:00Z",
                "tags": item.tags,
            }
            for item in items
        ],
    }
    return JSONResponse(content=feed, headers=FEED_HEADERS)


async def _stream_items(
    cursor: int, shutdown: anyio.Event
) -> AsyncGenerator[ServerSentEvent]:
    """Yield an init event, then each item stored after rowid cursor, with its rowid as id.

    The generator ends when shutdown is set, so the stream ends with its last chunk.
    The open-stream gauge counts the generator from its start until it closes.
    sse-starlette closes or cancels the generator when the client disconnects.
    """
    with metrics.SSE_CLIENTS.track_inprogress():
        yield ServerSentEvent(data='{"type":"init"}', id=str(cursor))
        while not shutdown.is_set():
            rows = await store.get_after(cursor, limit=STREAM_BATCH)
            for rowid, item in rows:
                cursor = rowid
                yield ServerSentEvent(data=item.model_dump_json(), id=str(rowid))
            if len(rows) < STREAM_BATCH:
                with anyio.move_on_after(STREAM_POLL_SECONDS):
                    await shutdown.wait()


@app.get("/api/stream/events")
async def stream_events(
    last_event_id: Annotated[int | None, Header(ge=0)] = None,
) -> EventSourceResponse:
    """Server-Sent Events stream of the activities that the store gets.

    The id of each event is a SQLite rowid. A browser that connects again sends
    the last id in the Last-Event-ID header and gets each item stored after it.
    sse-starlette sends an event named `ping` every STREAM_PING_SECONDS. When uvicorn
    starts to shut down, it sets the shutdown event and the stream ends.
    """
    latest = await store.latest_rowid()
    # An id above the newest rowid comes from a store that was replaced, for
    # example from a backup. Then the stream starts after the newest item.
    cursor = latest if last_event_id is None else min(last_event_id, latest)
    shutdown = anyio.Event()
    return EventSourceResponse(
        _stream_items(cursor, shutdown),
        ping=STREAM_PING_SECONDS,
        ping_message_factory=lambda: ServerSentEvent(event="ping", data='{"type":"ping"}'),
        shutdown_event=shutdown,
        shutdown_grace_period=STREAM_SHUTDOWN_GRACE_SECONDS,
    )


note_bearer = HTTPBearer(auto_error=False)


def require_note_key(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(note_bearer)],
) -> None:
    """Accept a note write only with the NOTE_API_KEY bearer token."""
    key = NOTE_API_KEY.get_secret_value()
    if not key:
        # 503, not 401: no client token can succeed until the operator sets the key.
        raise HTTPException(status_code=503, detail="Note writes are disabled")
    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode(), key.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )


@app.post("/api/notes", dependencies=[Depends(require_note_key)])
async def create_note(request: NoteCreateRequest) -> ActivityItem:
    """Post an authenticated micro-note into the personal event stream."""
    import uuid
    note_id = f"note-{uuid.uuid4().hex[:12]}"
    title = request.title or (request.content[:60] + "..." if len(request.content) > 60 else request.content)
    item = ActivityItem(
        id=note_id,
        source="note",
        source_id=note_id,
        title=title,
        content=request.content,
        url=f"https://{DOMAIN}/notes/{note_id}",
        tags=["note"] + request.tags,
    )
    await store.save_activity(item)
    return item


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """Serve the timeline page. The settings give the handle, the names and the links."""
    context = {
        "actor": ACTOR,
        "domain": DOMAIN,
        "display_name": DISPLAY_NAME,
        "github_username": GITHUB_USER,
        "pixelfed_url": PIXELFED_URL,
    }
    return templates.TemplateResponse(request, "index.html", context)
