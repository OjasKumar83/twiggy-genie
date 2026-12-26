"""What must hold for every endpoint, whoever calls it."""

import asyncio
import json
import uuid
from datetime import timedelta

import httpx2
import jwt
import pytest

from app.agent import llm
from app.api.rate_limit import Window
from app.config import Settings
from app.db.models import utcnow
from app.domain.errors import DomainError
from app.main import app
from tests.conftest import BASE, make_token

SECRET = "test-secret-that-is-long-enough-for-hs256"
OUR_SITE = "https://shop.example.com"
EVIL = "https://evil.example.net"
# Everything else must refuse a caller without a token.
OPEN = {
    ("POST", "/api/eval/token"),  # required by the hackathon
    ("POST", "/api/auth/signup"), ("POST", "/api/auth/login"), ("POST", "/api/auth/token"),
    ("POST", "/api/auth/logout"), ("GET", "/api/auth/areas"), ("GET", "/api/health"),
}  # fmt: skip


def account() -> dict:
    return {
        "name": "Asha", "email": f"{uuid.uuid4().hex}@example.com", "password": "long-enough",
        "diet": "veg", "city": "Pune",
    }  # fmt: skip


@pytest.fixture
def signed_in():
    with httpx2.Client(base_url=BASE, timeout=30) as client:
        body = account()
        assert client.post("/api/auth/signup", json=body).status_code == 201
        client.account = body
        yield client


def every_route() -> list[tuple[str, str]]:
    paths = app.openapi()["paths"]
    return [(method.upper(), path) for path, methods in paths.items() for method in methods]


def test_every_route_needs_a_token_unless_listed_as_open():
    routes = every_route()
    assert len(routes) > 20 and set(routes) >= OPEN
    for method, path in set(routes) - OPEN:
        url = BASE + path.replace("{", "").replace("}", "")
        assert httpx2.request(method, url, json={}).status_code == 401, (method, path)


def forge(**changes) -> str:
    now = utcnow()
    claims = {
        "iss": "twiggy", "sub": "someone", "aud": "twiggy-web", "iat": now, "exp": now + timedelta(hours=1),
        "ver": 0, "jti": uuid.uuid4().hex,
    } | changes  # fmt: skip
    key, algorithm = claims.pop("key", SECRET), claims.pop("alg", "HS256")
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm=algorithm)


def test_only_our_own_unexpired_tokens_work(signed_in):
    user_id = signed_in.get("/api/auth/me").json()["id"]

    def status(**changes) -> int:
        headers = {"Authorization": f"Bearer {forge(sub=user_id, **changes)}"}
        return httpx2.get(f"{BASE}/api/auth/me", headers=headers).status_code

    assert status() == 200
    for bad in (
        {"key": "another-secret-that-is-long-enough-1234"}, {"alg": "none", "key": None},
        {"aud": "twiggy-mcp"}, {"iss": "someone-else"}, {"exp": utcnow() - timedelta(minutes=1)},
        {"exp": None}, {"jti": None},
        {"ver": 1},
    ):  # fmt: skip
        assert status(**bad) == 401, bad


def test_a_token_from_the_eval_endpoint_does_not_open_the_website():
    headers = {"Authorization": f"Bearer {make_token()}"}
    assert httpx2.get(f"{BASE}/api/auth/me", headers=headers).status_code == 401


def test_signing_out_ends_a_copied_token(signed_in):
    copied = {"Authorization": f"Bearer {signed_in.cookies['twiggy_session']}"}
    assert httpx2.get(f"{BASE}/api/auth/me", headers=copied).status_code == 200
    assert signed_in.post("/api/auth/logout").status_code == 204
    assert httpx2.get(f"{BASE}/api/auth/me", headers=copied).status_code == 401


def test_another_frontend_can_use_a_bearer_token(signed_in):
    login = {k: signed_in.account[k] for k in ("email", "password")}
    reply = httpx2.post(f"{BASE}/api/auth/token", json=login)
    assert "set-cookie" not in reply.headers and reply.json()["token_type"] == "bearer"
    headers = {"Authorization": f"Bearer {reply.json()['access_token']}", "Origin": OUR_SITE}
    assert (
        httpx2.post(f"{BASE}/api/cart/items", json={"dish_id": "D9999"}, headers=headers).status_code == 404
    )
    assert httpx2.post(f"{BASE}/api/auth/token", json=login | {"password": "wrong"}).status_code == 401


def test_the_cookie_is_out_of_reach_of_javascript():
    cookie = httpx2.post(f"{BASE}/api/auth/signup", json=account()).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


@pytest.mark.parametrize("path", ["/api/cart/items", "/api/auth/login", "/mcp"])
def test_cors_answers_only_listed_websites(path):
    ask = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    ours = httpx2.options(BASE + path, headers=ask | {"Origin": OUR_SITE})
    assert ours.status_code == 200 and ours.headers["access-control-allow-origin"] == OUR_SITE
    assert ours.headers["access-control-allow-credentials"] == "true"
    assert (
        "access-control-allow-origin"
        not in httpx2.options(BASE + path, headers=ask | {"Origin": EVIL}).headers
    )


def test_another_website_cannot_act_with_the_cookie(signed_in):
    for origin, status in ((EVIL, 403), ("null", 403), (OUR_SITE, 204), (BASE, 204)):
        reply = signed_in.put("/api/saved/D0001", headers={"Origin": origin})
        assert reply.status_code == status, (origin, reply.text)
    login = {k: signed_in.account[k] for k in ("email", "password")}
    assert signed_in.post("/api/auth/login", json=login, headers={"Origin": EVIL}).status_code == 403


def test_answers_carry_safe_headers_everywhere(signed_in):
    for reply in (
        signed_in.get("/api/auth/me"),
        httpx2.get(f"{BASE}/api/nothing"),
        httpx2.post(f"{BASE}/mcp"),
    ):
        assert reply.headers["x-content-type-options"] == "nosniff"
        assert reply.headers["cache-control"] == "no-store" and "content-security-policy" in reply.headers


def test_huge_requests_are_refused():
    big = b"x" * 70_000
    assert httpx2.post(f"{BASE}/api/auth/login", content=big).status_code == 413
    assert httpx2.post(f"{BASE}/mcp", content=big).status_code == 413

    def pieces():  # sent without saying how long it is
        yield from (big, big)

    try:
        assert httpx2.post(f"{BASE}/api/auth/login", content=pieces()).status_code >= 400
    except httpx2.TransportError:
        pass  # hanging up is fine too


def test_a_crash_shows_no_details_and_can_be_read_by_our_website(monkeypatch, signed_in):
    def crash(*_):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("app.domain.saved.save", crash)
    reply = signed_in.put("/api/saved/D0001", headers={"Origin": OUR_SITE})
    assert reply.status_code == 500 and reply.json()["code"] == "SERVER" and "secret" not in reply.text
    assert reply.headers["access-control-allow-origin"] == OUR_SITE


def test_too_many_requests_are_refused():
    window = Window(60)
    for _ in range(3):
        window.use(("one",), 3)
    window.use(("other",), 3)
    with pytest.raises(DomainError, match="TOO_MANY_REQUESTS"):
        window.use(("one",), 3)


GOOD = {"database_url": "sqlite://", "jwt_secret": "k3-Zq8vT_0pLm5xWc2RbYh7NdUe9GsAf", "_env_file": None}


@pytest.mark.parametrize(
    "bad",
    [
        {"jwt_secret": "Tiny-Key-1"}, {"jwt_secret": "generate-a-long-random-string-please"},
        {"jwt_secret": "a" * 40},
        {"cors_origins": "*"}, {"cors_origins": "https://*.example.com"}, {"cors_origins": "example.com"},
        {"cookie_samesite": "none", "public_base_url": "http://localhost:8000"},
    ],
)  # fmt: skip
def test_unsafe_settings_stop_the_server_from_starting(bad):
    Settings(**GOOD)
    with pytest.raises(ValueError) as error:
        Settings(**GOOD | bad)
    assert bad.get("jwt_secret", "\0") not in str(error.value)


def test_paths_come_from_the_settings(monkeypatch):
    from app.config import get_settings
    from app.main import create_app

    monkeypatch.setenv("API_PREFIX", "v2/")
    get_settings.cache_clear()
    try:
        paths = create_app().openapi()["paths"]
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
    assert "/v2/cart" in paths and not any(p.startswith("/api") for p in paths)


# --- models ---


@pytest.fixture
def providers(monkeypatch):
    """Three made-up models. `down` lists those that fail; `asked` records every request."""
    down, asked = set(), []
    settings = Settings(**GOOD, llm_api_key="a", llm_backup_api_key="b", llm_requests_per_minute=6000)
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(llm, "_failed_at", {})
    monkeypatch.setattr(llm, "_limiters", {})

    async def post(model, body, timeout):
        asked.append((model.name, body))
        if model.name in down:
            raise httpx2.ConnectError("down")
        yield 'data: {"choices":[{"delta":{"content":"hi"}}]}'
        yield 'data: {"choices":[],"usage":{"prompt_tokens":5,"completion_tokens":1}}'
        yield "data: [DONE]"

    monkeypatch.setattr(llm, "_post", post)

    def ask(messages=()):
        async def run():
            return [part async for part in llm.stream(list(messages), [])][-1]

        return asyncio.run(run())

    return settings, down, asked, ask


def test_the_next_provider_answers_and_the_failed_one_rests(providers):
    settings, down, asked, ask = providers
    assert ask().model == settings.llm_model
    down.add(settings.llm_model)
    assert ask().model == settings.llm_backup_model
    asked.clear()
    assert ask().model == settings.llm_backup_model
    assert [name for name, _ in asked] == [settings.llm_backup_model]  # no waiting for the one that is down
    down.add(settings.llm_backup_model)
    assert ask().model == settings.llm_fallback_model
    down.add(settings.llm_fallback_model)
    with pytest.raises(llm.LLMError):
        ask()


def test_each_provider_gets_only_what_it_understands(providers):
    settings, down, asked, ask = providers
    call = {"id": "1", "type": "function", "function": {"name": "undo", "arguments": "{}"}}
    talk = [{"role": "assistant", "content": "", "tool_calls": [call | {"extra_content": {"x": 1}}]}]
    ask(talk)
    down.add(settings.llm_model)
    ask([{"role": "assistant", "content": "", "tool_calls": [call]}])
    nvidia, gemini = asked[0][1], asked[-1][1]
    assert "chat_template_kwargs" in nvidia and "extra_content" not in json.dumps(nvidia)
    assert "reasoning_effort" in gemini and "chat_template_kwargs" not in gemini
    assert "thought_signature" in json.dumps(gemini)
