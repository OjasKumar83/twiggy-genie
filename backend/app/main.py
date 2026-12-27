"""Puts the parts together: the API, the MCP server at /mcp and the built website."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, cart, catalog, chat, groups, orders, saved
from app.api import eval as eval_api
from app.api.middleware import BodyLimit, McpDispatch, SecurityHeaders, UnexpectedErrors
from app.config import get_settings
from app.db.seed import seed
from app.domain import menus
from app.domain.errors import FOR_PEOPLE, DomainError
from app.mcp.server import build_mcp_app

_STATUS = {
    "INVALID_LOGIN": 401,
    "UNAUTHENTICATED": 401,
    "DISH_NOT_FOUND": 404,
    "RESTAURANT_NOT_FOUND": 404,
    "ORDER_NOT_FOUND": 404,
    "GROUP_NOT_FOUND": 404,
    "NOT_THE_HOST": 403,
    "GROUP_CLOSED": 409,
    "GROUP_ALREADY_OPEN": 409,
    "GROUP_FULL": 409,
    "GROUP_DISH_UNSAFE": 409,
    "EMAIL_TAKEN": 409,
    "TOO_MANY_TRIES": 429,
    "TOO_MANY_REQUESTS": 429,
    "UNTRUSTED_ORIGIN": 403,
    "NOT_A_RECORDING": 415,
    "VOICE_UNAVAILABLE": 503,
    "DIFFERENT_RESTAURANT": 409,
    "ALLERGEN_CONFLICT": 409,
    "DIET_CONFLICT": 409,
    "RESTAURANT_CLOSED": 409,
    "CART_CHANGED": 409,
    "CANNOT_CANCEL": 409,
    "CONFIRMATION_USED": 409,
    "CONFIRMATION_EXPIRED": 409,
}


# One log line for each call Genie makes to our own server would drown everything else.
logging.getLogger("httpx2").setLevel(logging.WARNING)


def create_app() -> FastAPI:
    settings = get_settings()
    mcp_app = build_mcp_app()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        seed()
        menus.warm_up()
        async with mcp_app.router.lifespan_context(mcp_app):
            yield

    app = FastAPI(
        title="Twiggy Commerce API",
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    # The last one added runs first.
    app.add_middleware(McpDispatch, mcp_app=mcp_app, mcp_path=settings.mcp_path)
    app.add_middleware(UnexpectedErrors)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Mcp-Protocol-Version", "Mcp-Session-Id"],
        expose_headers=["Mcp-Session-Id", "WWW-Authenticate"],
        max_age=600,
    )
    recordings = {f"{settings.api_prefix}/chat/voice": settings.max_clip_bytes}
    app.add_middleware(BodyLimit, max_bytes=settings.max_body_bytes, exceptions=recordings)
    app.add_middleware(SecurityHeaders)

    @app.exception_handler(DomainError)
    async def on_domain_error(_: Request, error: DomainError) -> JSONResponse:
        body = {"code": error.code, "message": FOR_PEOPLE.get(error.code, error.message)}
        return JSONResponse(body, status_code=_STATUS.get(error.code, 400))

    routes = APIRouter(prefix=settings.api_prefix)
    for module in (eval_api, auth, catalog, cart, groups, orders, chat, saved):
        routes.include_router(module.router)

    @routes.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(routes)
    return app


app = create_app()
