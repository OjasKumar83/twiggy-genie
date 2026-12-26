"""Streaming client for OpenAI-compatible providers. If one model fails, the next one answers."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field, replace

import httpx2

from app.config import get_settings

log = logging.getLogger(__name__)
# This long without a single byte means the model is stuck, so try the other one.
QUICK, SLOW = httpx2.Timeout(12, connect=5), httpx2.Timeout(30, connect=5)


class LLMError(Exception):
    """No model could answer."""


@dataclass
class Reply:
    text: str = ""
    tool_calls: list[dict] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    model: str = ""
    queued: float = 0  # seconds spent waiting for our own request limit


class _Limiter:
    """Space out requests so that bursts stay under the provider's per-minute limit."""

    def __init__(self, per_minute: int) -> None:
        self.gap = 60 / per_minute
        self._next = 0.0

    async def wait(self) -> float:
        now = time.monotonic()
        # Allow a short burst: a conversation needs several quick calls in a row.
        start = max(now, self._next)
        self._next = max(self._next, now - 5 * self.gap) + self.gap
        if start - now > 0:
            await asyncio.sleep(start - now)
        return start - now


@dataclass(frozen=True)
class Model:
    base_url: str
    key: str
    name: str
    per_minute: int
    thinks_with_tools: bool = False


_limiters: dict[str, _Limiter] = {}  # one for each provider, because each counts its own requests
_failed_at: dict[Model, float] = {}
REST_SECONDS = 60


def models() -> list[Model]:
    """In the order to try them. A model that just failed goes last for a minute, so nobody waits for it."""
    s = get_settings()
    main = Model(s.llm_base_url, s.llm_api_key, s.llm_model, s.llm_requests_per_minute)
    found = [main]
    if s.llm_backup_api_key and s.llm_backup_model:
        found.append(
            Model(
                s.llm_backup_base_url,
                s.llm_backup_api_key,
                s.llm_backup_model,
                s.llm_backup_requests_per_minute,
            )
        )
    if s.llm_fallback_model:
        # This small model picks the wrong tool without hidden reasoning.
        found.append(replace(main, name=s.llm_fallback_model, thinks_with_tools=True))
    now = time.monotonic()
    return sorted(found, key=lambda m: now - _failed_at.get(m, -REST_SECONDS) < REST_SECONDS)


def _thinking_off(base_url: str) -> dict:
    """Each provider has its own switch for hidden reasoning, and may refuse one it does not know."""
    if "nvidia.com" in base_url:
        return {"chat_template_kwargs": {"enable_thinking": False}}
    if "googleapis.com" in base_url:
        return {"reasoning_effort": "low"}  # newer Gemini models cannot turn it off completely
    return {}


def _for_provider(messages: list[dict], base_url: str) -> list[dict]:
    """Gemini wants its own signature back on every tool call; others may refuse the extra field."""
    google = "googleapis.com" in base_url
    unsigned = {"google": {"thought_signature": "skip_thought_signature_validator"}}
    ready = []
    for message in messages:
        if calls := message.get("tool_calls"):
            plain = [{k: v for k, v in c.items() if k != "extra_content"} for c in calls]
            if google:
                plain = [
                    p | {"extra_content": c.get("extra_content") or unsigned}
                    for p, c in zip(plain, calls, strict=True)
                ]
            message = message | {"tool_calls": plain}
        ready.append(message)
    return ready


async def _post(model: Model, body: dict, timeout: httpx2.Timeout) -> AsyncIterator[str]:
    """Send one request and yield the lines of the streamed answer."""
    async with (
        httpx2.AsyncClient(timeout=timeout) as http,
        http.stream(
            "POST",
            f"{model.base_url}/chat/completions",
            json=body,
            headers={"Authorization": f"Bearer {model.key.strip()}"},
        ) as response,
    ):
        response.raise_for_status()
        async for line in response.aiter_lines():
            yield line


def _merge_tool_call(calls: list[dict], delta: dict) -> None:
    index = delta.get("index") or 0
    while len(calls) <= index:
        calls.append({"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
    call, function = calls[index], delta.get("function") or {}
    call["id"] = delta.get("id") or call["id"] or f"call_{index}_{time.monotonic_ns()}"
    if extra := delta.get("extra_content"):
        call["extra_content"] = extra
    call["function"]["name"] += function.get("name") or ""
    call["function"]["arguments"] += function.get("arguments") or ""


async def stream(
    messages: list[dict], tools: list[dict], *, temperature: float = 0, must_call: bool = False
) -> AsyncIterator[str | Reply]:
    """Yield text as it arrives, then one Reply. Falls back only if nothing was shown yet."""
    problem = "no model configured"
    for model in models():
        if not model.key:
            continue
        reply = Reply(model=model.name)
        thinking = get_settings().llm_thinking or (model.thinks_with_tools and bool(tools))
        body = {
            "model": model.name,
            "messages": _for_provider(messages, model.base_url),
            "temperature": temperature,
            "max_tokens": 2048,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            body |= {"tools": tools, "tool_choice": "required" if must_call else "auto"}
        if not thinking:
            # The main model decides as well without it, and answers in about 1 second, not 7.
            body |= _thinking_off(model.base_url)
        try:
            limiter = _limiters.setdefault(model.base_url, _Limiter(model.per_minute))
            reply.queued = await limiter.wait()
            async for line in _post(model, body, SLOW if thinking else QUICK):
                if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                    continue
                chunk = json.loads(line[5:])
                if usage := chunk.get("usage"):
                    reply.tokens_in = usage.get("prompt_tokens") or 0
                    reply.tokens_out = usage.get("completion_tokens") or 0
                for choice in chunk.get("choices") or []:
                    delta = choice.get("delta") or {}
                    for call in delta.get("tool_calls") or []:
                        _merge_tool_call(reply.tool_calls, call)
                    if text := delta.get("content"):
                        reply.text += text
                        yield text
            if reply.text.strip() or reply.tool_calls:
                _failed_at.pop(model, None)
                yield reply
                return
            problem = f"{model.name}: empty reply"
        except (httpx2.HTTPError, json.JSONDecodeError) as error:
            status = getattr(getattr(error, "response", None), "status_code", "")
            problem = f"{model.name}: {type(error).__name__} {status}".strip()
            if reply.text:
                raise LLMError(problem) from error
        _failed_at[model] = time.monotonic()
        log.warning("LLM attempt failed: %s", problem)
    raise LLMError(problem)
