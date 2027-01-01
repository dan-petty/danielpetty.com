"""Cache policy and content version for the files that the app serves under `/static`."""

import hashlib
from pathlib import Path

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Each template link carries the version query `v`, so a changed static file has
# a new address. A browser can then keep a versioned file for a year with no
# revalidation, and a new file always comes from its new address. A font file is
# the exception: `fonts.css` names it with no version.
STATIC_CACHE_CONTROL = "public, max-age=31536000, immutable"
CACHEABLE_STATUSES = frozenset({200, 206, 304})

STATIC_DIR = Path(__file__).resolve().parent / "static"


class StaticCacheControlMiddleware:
    """Add the static cache policy to a successful response for a file under `/static/`.

    The middleware is the pure ASGI form from the Starlette documentation, as
    `ContentSecurityPolicyMiddleware` is. It does not wrap the response body.

    A path outside `/static/` and an error status (`4xx` or `5xx`) keep their
    own headers. Thus a missing file is not cached as immutable for a year.
    """

    def __init__(self, app: ASGIApp, cache_control: str = STATIC_CACHE_CONTROL) -> None:
        self.app = app
        self.cache_control = cache_control

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/static/"):
            await self.app(scope, receive, send)
            return

        async def send_with_cache(message: Message) -> None:
            if (
                message["type"] == "http.response.start"
                and message["status"] in CACHEABLE_STATUSES
            ):
                MutableHeaders(scope=message)["Cache-Control"] = self.cache_control
            await send(message)

        await self.app(scope, receive, send_with_cache)


def static_version(static_dir: Path = STATIC_DIR) -> str:
    """Return a short version of the name and content of every file under the directory.

    The walk uses sorted relative POSIX paths, so the value does not depend on
    the order of the file system or on a file timestamp. The value changes when
    a file of the directory changes, with no deploy setting or person step.
    """
    digest = hashlib.sha256()
    files = sorted(
        (file for file in static_dir.rglob("*") if file.is_file()),
        key=lambda file: file.relative_to(static_dir).as_posix(),
    )
    for file in files:
        digest.update(file.relative_to(static_dir).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(file.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:12]
