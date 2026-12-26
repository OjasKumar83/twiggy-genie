"""Each test process runs the real server on its own port and database, and talks to it over HTTP."""

import os
import socket
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

_tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    PORT = s.getsockname()[1]
BASE = f"http://127.0.0.1:{PORT}"
# Set TEST_DATABASE_URL to run on Postgres. Its tables are dropped first, so only a test database is accepted.
_external = os.getenv("TEST_DATABASE_URL", "")
if _external and not _external.partition("?")[0].rsplit("/", 1)[-1].startswith("twiggy_test"):
    raise RuntimeError("TEST_DATABASE_URL must point to a database whose name starts with twiggy_test")
os.environ["DATABASE_URL"] = _external or f"sqlite:///{(Path(_tmp.name) / 'test.db').as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ["PUBLIC_BASE_URL"] = BASE
os.environ["CORS_ORIGINS"] = "https://shop.example.com, http://localhost:5173"
# The tests make many users from one address.
os.environ |= {"SIGNUPS_PER_HOUR": "10000", "EVAL_TOKENS_PER_HOUR": "10000", "MCP_INTERNAL_URL": ""}
os.environ |= {"API_PREFIX": "/api", "MCP_PATH": "/mcp", "COOKIE_SAMESITE": "lax"}

import httpx2  # noqa: E402
import pytest  # noqa: E402
import uvicorn  # noqa: E402
from mcp.client.session import ClientSession  # noqa: E402
from mcp.client.streamable_http import streamable_http_client  # noqa: E402

from app.db.models import Base  # noqa: E402
from app.db.session import get_engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def server():
    if _external:
        Base.metadata.drop_all(get_engine())
    instance = uvicorn.Server(uvicorn.Config("app.main:app", port=PORT, log_level="warning"))
    thread = threading.Thread(target=instance.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 30
    while not instance.started:
        assert thread.is_alive() and time.monotonic() < deadline, "server did not start"
        time.sleep(0.05)
    yield
    instance.should_exit = True
    thread.join(10)


def make_token(diet="nonveg", allergens=(), city="Bengaluru", budget=None) -> str:
    body = {"diet": diet, "allergens": list(allergens), "city": city, "budget": budget}
    response = httpx2.post(f"{BASE}/api/eval/token", json=body)
    assert response.status_code == 200, response.text
    return response.json()["token"]


class Client:
    def __init__(self, session: ClientSession):
        self.session = session

    async def ok(self, tool: str, **args) -> dict:
        result = await self.session.call_tool(tool, args)
        assert not result.is_error, result.content
        return result.structured_content

    async def fails(self, tool: str, code: str, **args) -> None:
        result = await self.session.call_tool(tool, args)
        assert result.is_error, f"expected {code}, got {result.structured_content}"
        assert code in result.content[0].text


@asynccontextmanager
async def connect(token: str):
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http,
        streamable_http_client(f"{BASE}/mcp", http_client=http) as streams,
        ClientSession(streams[0], streams[1]) as session,
    ):
        await session.initialize()
        yield Client(session)
