"""Security headers that the app sets on its own responses."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# The pages load their script and each stylesheet of their own, also the design
# base, from this origin. They load the font stylesheet and the font files of
# the design base from Google Fonts, as the gallery page does: these are the
# only two outside origins. The policy allows no inline script or style.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'self'"
)


class ContentSecurityPolicyMiddleware:
    """Add the Content-Security-Policy header to each HTTP response.

    The app sets the policy itself, so the policy holds behind Traefik on k3s,
    or with no proxy. Other sites behind the same proxy, such
    as Pixelfed, do not get it.

    This is the pure ASGI middleware form from the Starlette documentation. It
    does not wrap the response body, so streamed responses (SSE) stay intact.
    """

    def __init__(self, app: ASGIApp, policy: str = CONTENT_SECURITY_POLICY) -> None:
        self.app = app
        self.policy = policy

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_policy(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["Content-Security-Policy"] = self.policy
            await send(message)

        await self.app(scope, receive, send_with_policy)
