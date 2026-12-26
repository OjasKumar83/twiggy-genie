from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api import auth, cart, catalog, chat, orders, saved
from app.api import eval as eval_api
from app.db.seed import seed
from app.domain.errors import FOR_PEOPLE, DomainError
from app.mcp.server import build_mcp_app

_STATUS = {
    "INVALID_LOGIN": 401,
    "UNAUTHENTICATED": 401,
    "DISH_NOT_FOUND": 404,
    "RESTAURANT_NOT_FOUND": 404,
    "ORDER_NOT_FOUND": 404,
    "EMAIL_TAKEN": 409,
    "TOO_MANY_TRIES": 429,
    "DIFFERENT_RESTAURANT": 409,
    "ALLERGEN_CONFLICT": 409,
    "DIET_CONFLICT": 409,
    "RESTAURANT_CLOSED": 409,
    "CART_CHANGED": 409,
    "CANNOT_CANCEL": 409,
    "CONFIRMATION_USED": 409,
    "CONFIRMATION_EXPIRED": 409,
}


class McpDispatch:
    """Send /mcp and its OAuth metadata to the MCP app; everything else goes to FastAPI."""

    def __init__(self, app: ASGIApp, mcp_app: ASGIApp):
        self.app = app
        self.mcp_app = mcp_app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "")
        is_mcp = path == "/mcp" or path.startswith("/.well-known/oauth-protected-resource")
        await (self.mcp_app if is_mcp else self.app)(scope, receive, send)


def create_app() -> FastAPI:
    mcp_app = build_mcp_app()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        seed()
        async with mcp_app.router.lifespan_context(mcp_app):
            yield

    app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
    app.add_middleware(McpDispatch, mcp_app=mcp_app)
    for module in (eval_api, auth, catalog, cart, orders, chat, saved):
        app.include_router(module.router)

    @app.exception_handler(DomainError)
    async def on_domain_error(_: Request, error: DomainError) -> JSONResponse:
        body = {"code": error.code, "message": FOR_PEOPLE.get(error.code, error.message)}
        return JSONResponse(body, status_code=_STATUS.get(error.code, 400))

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
