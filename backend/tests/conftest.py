"""Each test process runs the real server on its own port and database, and talks to it over HTTP."""

import json
import os
import socket
import tempfile
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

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

from app.agent import llm  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.db.session import get_engine  # noqa: E402

PASSWORD = "correct-horse-battery"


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


@pytest.fixture
def anyio_backend():
    return "asyncio"


NewUser = Callable[..., httpx2.Client]


def new_client() -> httpx2.Client:
    return httpx2.Client(base_url=BASE, timeout=10)


def account(**overrides) -> dict:
    return {
        "name": "Asha",
        "email": f"{uuid4().hex}@example.com",
        "password": PASSWORD,
        "diet": "nonveg",
        "allergens": [],
        "city": "Bengaluru",
    } | overrides


@pytest.fixture
def new_user() -> Iterator[NewUser]:
    """Sign up a fresh user and return a client holding their session cookie."""
    clients: list[httpx2.Client] = []

    def make(**overrides) -> httpx2.Client:
        client = new_client()
        clients.append(client)
        response = client.post("/api/auth/signup", json=account(**overrides))
        assert response.status_code == 201, response.text
        return client

    yield make
    for client in clients:
        client.close()


class Script:
    """Stands in for the model. Each step is text, or a (tool, args) call, or an exception."""

    def __init__(self):
        self.steps: list = []
        self.requests: list[tuple[list[dict], list[dict]]] = []

    async def stream(self, messages, tools, *, temperature=0, must_call=False):
        self.requests.append((json.loads(json.dumps(messages)), tools))
        step = self.steps.pop(0) if self.steps else "Done."
        if isinstance(step, Exception):
            raise step
        if isinstance(step, str):
            yield step
            yield llm.Reply(text=step)
            return
        name, args = step
        function = {"name": name, "arguments": args if isinstance(args, str) else json.dumps(args)}
        call = {"id": f"c{len(self.requests)}", "type": "function", "function": function}
        yield llm.Reply(tool_calls=[call])


@pytest.fixture
def model(monkeypatch) -> Script:
    script = Script()
    monkeypatch.setattr(llm, "stream", script.stream)
    return script


@pytest.fixture
def user() -> Iterator[httpx2.Client]:
    with httpx2.Client(base_url=BASE, timeout=30) as client:
        yield client
