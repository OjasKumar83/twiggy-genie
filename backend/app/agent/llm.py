"""Streaming client for any OpenAI-compatible provider, with a request limit and a fallback model."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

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

    def __init__(self) -> None:
        self._next = 0.0

    async def wait(self) -> float:
        gap = 60 / get_settings().llm_requests_per_minute
        now = time.monotonic()
        # Allow a short burst: a conversation needs several quick calls in a row.
        start = max(now, self._next)
        self._next = max(self._next, now - 5 * gap) + gap
        if start - now > 0:
            await asyncio.sleep(start - now)
        return start - now


_limiter = _Limiter()


def _targets() -> list[tuple[str, str, str]]:
    s = get_settings()
    targets = [(s.llm_base_url, s.llm_api_key, s.llm_model)]
    if s.llm_fallback_model:
        base, key = s.llm_fallback_base_url or s.llm_base_url, s.llm_fallback_api_key or s.llm_api_key
        targets.append((base, key, s.llm_fallback_model))
    return targets


def _merge_tool_call(calls: list[dict], delta: dict) -> None:
    index = delta.get("index") or 0
    while len(calls) <= index:
        calls.append({"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
    call, function = calls[index], delta.get("function") or {}
    call["id"] = delta.get("id") or call["id"] or f"call_{index}_{time.monotonic_ns()}"
    call["function"]["name"] += function.get("name") or ""
    call["function"]["arguments"] += function.get("arguments") or ""


async def stream(
    messages: list[dict], tools: list[dict], *, temperature: float = 0, must_call: bool = False
) -> AsyncIterator[str | Reply]:
    """Yield text as it arrives, then one Reply. Falls back only if nothing was shown yet."""
    problem = "no model configured"
    for number, (base, key, model) in enumerate(_targets()):
        reply = Reply(model=model)
        body = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 2048,
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "required" if must_call else "auto"
        # The main model decides as well without hidden reasoning and answers in about 1 second, not 7.
        # The small fallback picks the wrong tool without it, so it may think when it has a choice to make.
        thinking = get_settings().llm_thinking or (number > 0 and bool(tools))
        if not thinking:
            body["chat_template_kwargs"] = {"enable_thinking": False}
        try:
            reply.queued = await _limiter.wait()
            async with (
                httpx2.AsyncClient(timeout=SLOW if thinking else QUICK) as http,
                http.stream(
                    "POST",
                    f"{base.rstrip('/')}/chat/completions",
                    json=body,
                    headers={"Authorization": f"Bearer {key.strip()}"},
                ) as response,
            ):
                response.raise_for_status()
                async for line in response.aiter_lines():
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
                yield reply
                return
            problem = f"{model}: empty reply"
        except (httpx2.HTTPError, json.JSONDecodeError) as error:
            status = getattr(getattr(error, "response", None), "status_code", "")
            problem = f"{model}: {type(error).__name__} {status}".strip()
            if reply.text:
                raise LLMError(problem) from error
        log.warning("LLM attempt failed: %s", problem)
    raise LLMError(problem)
