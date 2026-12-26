"""The model router: rank, spill-over, rests, limits, and what each provider is sent."""

import asyncio
import json

import httpx2
import pytest

from app.agent import llm, router
from app.agent.router import DAY, Budget, Model, Router
from app.config import Settings

GOOD = {"database_url": "sqlite://", "jwt_secret": "k3-Zq8vT_0pLm5xWc2RbYh7NdUe9GsAf", "_env_file": None}


def model(name: str, provider="one", per_minute=6000, per_day=0, group=None, **more) -> Model:
    url = more.pop("url", "https://one.example/v1")
    return Model(
        provider, name, url, "key", per_minute, per_day, group or provider, more.pop("options", {}), **more
    )


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(router.time, "monotonic", lambda: now[0])
    return now


@pytest.fixture
def ask(monkeypatch):
    """ask(models) -> name of the model that answered. `ask.down` maps a name to its failure."""

    async def post(m, body, timeout):
        run.asked.append((m.name, body, timeout))
        if problem := run.down.get(m.name):
            raise problem
        yield 'data: {"choices":[{"delta":{"content":"hi"}}]}'
        yield "data: [DONE]"

    def run(chain: Router, messages=(), tools=()):
        monkeypatch.setattr(llm, "get_router", lambda: chain)

        async def go():
            return [part async for part in llm.stream(list(messages), list(tools))][-1]

        return asyncio.run(go()).model

    run.asked, run.down = [], {}
    monkeypatch.setattr(llm, "_post", post)
    return run


def refused(status: int, **headers) -> httpx2.HTTPStatusError:
    request = httpx2.Request("POST", "https://one.example")
    headers = {k.replace("_", "-"): v for k, v in headers.items()}
    return httpx2.HTTPStatusError("no", request=request, response=httpx2.Response(status, headers=headers))


def test_the_best_model_answers_and_a_failed_one_rests(ask, monkeypatch):
    chain = Router([model("a"), model("b"), model("c")])
    assert ask(chain) == "a"
    ask.down["a"] = httpx2.ConnectError("down")
    assert ask(chain) == "b"
    ask.asked.clear()
    assert ask(chain) == "b" and [name for name, *_ in ask.asked] == ["b"]  # nobody waits for "a" again
    ask.down |= {"b": refused(500), "c": refused(500)}
    with pytest.raises(llm.LLMError):
        ask(chain)
    ask.down.clear()
    monkeypatch.setattr(chain, "_next_probe", 0)  # a few seconds later
    assert ask(chain)  # all are resting, and one is still tried


def test_a_busy_model_passes_requests_to_the_next(clock):
    chain = Router([model("best", per_minute=30), model("next", "two", per_minute=30)])
    answered = []
    for _ in range(8):
        chosen = chain.choose(set())
        chain.start(chosen)
        answered.append(chosen.name)
    assert answered == ["best"] * 6 + ["next"] * 2
    clock[0] += 60
    assert chain.choose(set()).name == "best"


def test_no_minute_goes_over_the_limit(clock):
    budget, sent = Budget(30), []
    for _ in range(120):
        sent.append(clock[0] + budget.take(clock[0]))
        clock[0] += 0.5
    assert max(sum(t <= s < t + 60 for s in sent) for t in sent) <= 35


def test_the_daily_limit_holds_for_a_day(clock):
    chain = Router([model("best", per_day=2), model("next", "two")])
    for expected in ("best", "best", "next"):
        assert chain.choose(set()).name == expected
        chain.start(chain.choose(set()))
        clock[0] += 1
    assert Router([model("only", per_day=1)]).choose(set())
    clock[0] += DAY
    assert chain.choose(set()).name == "best"


def test_an_account_problem_rests_every_model_that_shares_the_limit(clock):
    chain = Router([model("a"), model("b"), model("c", "two")])
    chain.failed(chain.models[0], refused(429, retry_after="7").response)
    assert chain.choose(set()).name == "c"
    clock[0] += 8
    assert chain.choose(set()).name == "a"
    # A model that hangs says nothing about its neighbours.
    chain.failed(chain.models[0])
    assert chain.choose(set()).name == "b"


def test_repeated_failures_rest_longer_and_success_clears_them(clock):
    chain = Router([model("a")])
    only, rests = chain.models[0], []
    for _ in range(8):
        chain.failed(only)
        rests.append(chain.rest(only, clock[0]))
    assert rests == [60, 120, 240, 480, 960, 1920, 3600, 3600]
    chain.worked(only)
    assert chain.rest(only, clock[0]) == 0


def test_each_provider_gets_only_what_it_understands(ask):
    call = {"id": "1", "type": "function", "function": {"name": "undo", "arguments": "{}"}}
    talk = [{"role": "assistant", "content": "", "tool_calls": [call | {"extra_content": {"x": 1}}]}]
    tool = {"type": "function", "function": {"name": "undo"}}
    plain = model("plain", options={"switch": "off"})
    google = model("google", url="https://generativelanguage.googleapis.com/v1beta/openai")
    ask(Router([plain]), talk)
    assert ask.asked[-1][1]["switch"] == "off" and "extra_content" not in json.dumps(ask.asked[-1][1])
    ask(Router([google]), talk)
    assert '"x": 1' in json.dumps(ask.asked[-1][1])
    ask(Router([google]), [{"role": "assistant", "content": "", "tool_calls": [call]}])
    assert "thought_signature" in json.dumps(ask.asked[-1][1])
    # A model that needs its reasoning keeps it when choosing an action, and gets more time.
    ask(Router([model("thinker", options={"switch": "off"}, thinks=True)]), tools=[tool])
    assert "switch" not in ask.asked[-1][1] and ask.asked[-1][2] is llm.SLOW


def configure(monkeypatch, **env) -> list[Model]:
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    settings = Settings(**GOOD)
    monkeypatch.setattr(router, "get_settings", lambda: settings)
    return router.configured()


def test_any_provider_can_be_added_from_the_env_file(monkeypatch):
    models = configure(
        monkeypatch,
        LLM__ACME__URL="https://acme.example/v1/", LLM__ACME__KEY="k", LLM__ACME__OPTIONS='{"a": null}',
        LLM__GROQ__KEY="g", LLM_MODELS__1="acme:big:free", LLM_MODELS__2="", LLM_MODELS__10="gemini:x",
        LLM_MODELS__9="groq:openai/gpt-oss-120b",
    )  # fmt: skip
    assert [(m.provider, m.name) for m in models] == [
        ("acme", "big:free"), ("groq", "openai/gpt-oss-120b"), ("gemini", "x"),
    ]  # fmt: skip
    acme, groq, gemini = models
    assert (acme.url, acme.options) == ("https://acme.example/v1", {"a": None})
    assert groq.url == "https://api.groq.com/openai/v1" and groq.limit_group != "groq"  # known already
    assert not gemini.key and "'g'" not in repr(groq)


@pytest.mark.parametrize(
    "env",
    [{"LLM_MODELS__1": "typo:x"}, {"LLM_MODELS__1": "nvidia"},
     {"LLM__CLOUDFLARE__KEY": "secret-1", "LLM_MODELS__1": "cloudflare:x"},
     {"LLM__GROQ__PER_MINUTE": "secret-1"}],
)  # fmt: skip
def test_a_mistake_in_the_model_settings_is_explained_without_showing_values(monkeypatch, env):
    with pytest.raises(ValueError) as error:
        configure(monkeypatch, **env)
    assert "LLM" in str(error.value).upper() and "secret-1" not in str(error.value)
