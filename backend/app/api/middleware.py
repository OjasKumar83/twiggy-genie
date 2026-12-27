"""Applied to every request, including /mcp. Plain ASGI, so streamed replies pass through untouched."""

import logging

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = logging.getLogger(__name__)


class McpDispatch:
    """Send MCP_PATH and its OAuth metadata to the MCP app; everything else goes to FastAPI."""

    def __init__(self, app: ASGIApp, mcp_app: ASGIApp, mcp_path: str):
        self.app, self.mcp_app, self.mcp_path = app, mcp_app, mcp_path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        is_mcp = path == self.mcp_path or path.startswith("/.well-known/oauth-protected-resource")
        await (self.mcp_app if is_mcp else self.app)(scope, receive, send)


class UnexpectedErrors:
    """Answer a crash with our usual error shape, and keep its details in the server log only.

    It runs inside the CORS middleware, so a website on another address can read the answer too.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        started = False

        async def watched(message: Message) -> None:
            nonlocal started
            started = True
            await send(message)

        try:
            await self.app(scope, receive, watched)
        except Exception:
            if started or scope["type"] != "http":
                raise
            log.exception("Unexpected error in %s %s", scope["method"], scope["path"])
            body = {"code": "SERVER", "message": "Something went wrong on our side. Please try again."}
            await JSONResponse(body, status_code=500)(scope, receive, send)


class SecurityHeaders:
    """Tell browsers never to frame, guess the type of, or store what we send."""

    HEADERS = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
        "Cache-Control": "no-store",
    }

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in self.HEADERS.items():
                    headers[name] = value
                if scope["path"] != "/docs":  # that page loads its viewer from a CDN
                    headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
            await send(message)

        await self.app(scope, receive, with_headers if scope["type"] == "http" else send)


class BodyLimit:
    """Refuse oversized requests before they are read into memory."""

    def __init__(self, app: ASGIApp, max_bytes: int, exceptions: dict[str, int]):
        self.app, self.max_bytes, self.exceptions = app, max_bytes, exceptions

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        most = self.exceptions.get(scope["path"], self.max_bytes)
        declared = Headers(scope=scope).get("content-length", "0")
        if not declared.isdigit() or int(declared) > most:
            body = {"code": "TOO_LARGE", "message": "That request is too large."}
            await JSONResponse(body, status_code=413)(scope, receive, send)
            return
        read = 0

        async def limited() -> Message:
            nonlocal read
            message = await receive()
            read += len(message.get("body", b""))
            if read > most:  # no honest length was declared, so stop listening
                return {"type": "http.disconnect"}
            return message

        await self.app(scope, limited, send)
