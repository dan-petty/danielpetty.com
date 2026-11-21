"""FastAPI application for danielpetty.com event stream and ActivityPub actor."""

import asyncio
import logging
import os
import secrets
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, Security
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles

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
from src.html_pages import build_note_page
from src.models import ActivityItem, NoteCreateRequest
from src.security import ContentSecurityPolicyMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("event-stream")

# Configuration from environment
DOMAIN = os.getenv("APP_DOMAIN", "danielpetty.com")
ACTOR = os.getenv("ACTOR_NAME", "dan")
DISPLAY_NAME = os.getenv("DISPLAY_NAME", "Daniel Petty")
SUMMARY = os.getenv("SUMMARY", "Personal public internet activity stream and federated notes")
GITHUB_USER = os.getenv("GITHUB_USERNAME", "dan-petty")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
BLOG_RSS = [url.strip() for url in os.getenv("BLOG_RSS_URLS", "").split(",") if url.strip()]
HARVEST_INTERVAL = int(os.getenv("HARVEST_INTERVAL_SECONDS", "300"))
DB_PATH = os.getenv("EVENT_DB_PATH", "/data/events.db")
NOTE_API_KEY = os.getenv("NOTE_API_KEY", "")

store = ActivityStore(DB_PATH)
harvester = ActivityHarvester(store, GITHUB_USER, GITHUB_TOKEN, BLOG_RSS)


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
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application startup and shutdown management."""
    await store.initialize()
    logger.info("Activity database initialized at %s", DB_PATH)
    harvest_task = asyncio.create_task(_background_harvest_loop())
    yield
    harvest_task.cancel()
    try:
        await harvest_task
    except asyncio.CancelledError:
        pass
    logger.info("Background harvester terminated cleanly.")


app = FastAPI(
    title="danielpetty.com Event Stream",
    description="Personal public internet activity stream and ActivityPub actor",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(ContentSecurityPolicyMiddleware)

STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    """Liveness and health check endpoint."""
    count = await store.count()
    return {"status": "ok", "domain": DOMAIN, "activities_count": count}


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
async def get_note_page(item_id: str) -> HTMLResponse:
    """HTML page at the url of a note. Only notes have a url on this domain."""
    item = await _get_item_or_404(item_id)
    if item.source != "note":
        raise HTTPException(status_code=404, detail="Note not found")
    return HTMLResponse(build_note_page(DOMAIN, ACTOR, item))


@app.get("/api/activities")
async def list_activities(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> list[ActivityItem]:
    """Retrieve normalized recent activities in JSON format."""
    return await store.get_recent(limit=limit, offset=offset)


@app.get("/feed.json")
async def json_feed() -> JSONResponse:
    """Syndicate activity feed in JSON Feed v1.1 format."""
    items = await store.get_recent(limit=50)
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": f"{DISPLAY_NAME} — Personal Activity Stream",
        "home_page_url": f"https://{DOMAIN}/",
        "feed_url": f"https://{DOMAIN}/feed.json",
        "description": SUMMARY,
        "items": [
            {
                "id": item.id,
                "url": item.url,
                "title": item.title,
                "content_text": item.content,
                "date_published": item.published_at,
                "tags": item.tags,
            }
            for item in items
        ],
    }
    return JSONResponse(content=feed)


@app.get("/api/stream/events")
async def stream_events(request: Request) -> StreamingResponse:
    """Server-Sent Events (SSE) endpoint for real-time activity streaming."""

    async def event_generator() -> AsyncGenerator[str, None]:
        seen_ids = {item.id for item in await store.get_recent(limit=20)}
        yield f"data: {{\"type\":\"init\",\"count\":{len(seen_ids)}}}\n\n"
        while True:
            if await request.is_disconnected():
                break
            await asyncio.sleep(10)
            recent = await store.get_recent(limit=10)
            for item in recent:
                if item.id not in seen_ids:
                    seen_ids.add(item.id)
                    yield f"data: {item.model_dump_json()}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


note_bearer = HTTPBearer(auto_error=False)


def require_note_key(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(note_bearer)],
) -> None:
    """Accept a note write only with the NOTE_API_KEY bearer token."""
    if not NOTE_API_KEY:
        # 503, not 401: no client token can succeed until the operator sets the key.
        raise HTTPException(status_code=503, detail="Note writes are disabled")
    if credentials is None or not secrets.compare_digest(
        credentials.credentials.encode(), NOTE_API_KEY.encode()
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
async def index() -> Response:
    """Serve personal event stream web interface."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return HTMLResponse("<h1>danielpetty.com</h1><p>Personal Fediverse Event Stream</p>")
