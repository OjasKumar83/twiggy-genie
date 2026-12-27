"""Streaming client for OpenAI-compatible providers. The router picks the model; if it fails, the next one."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from functools import lru_cache

import httpx2

from app.agent.router import Model, get_router
from app.config import get_settings

log = logging.getLogger(__name__)
# This long without a single byte means the model is stuck, so try another one.
QUICK, SLOW = 8, 30
# Nobody waits longer than this for a first word, however many models are tried.
GIVE_UP_SECONDS = 15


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


def _for_provider(messages: list[dict], model: Model) -> list[dict]:
    """Gemini wants its own signature back on every tool call; others may refuse the extra field."""
    google = "googleapis.com" in model.url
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
            ready.append(message | {"tool_calls": plain})
        else:
            ready.append(message)
    return ready


@lru_cache
def client() -> httpx2.AsyncClient:
    """One client for all requests: it keeps connections open, and starting one takes 14 ms."""
    return httpx2.AsyncClient(limits=httpx2.Limits(max_connections=200, keepalive_expiry=30))


async def post(model: Model, body: dict, silence: float) -> AsyncIterator[str]:
    """Send one request and yield the lines of the streamed answer."""
    timeout = httpx2.Timeout(silence, connect=min(silence, 5))
    url, headers = f"{model.url}/chat/completions", {"Authorization": f"Bearer {model.key}"}
    async with client().stream("POST", url, json=body, headers=headers, timeout=timeout) as response:
        response.raise_for_status()
        async for line in response.aiter_lines():
            yield line


def merge_tool_call(calls: list[dict], delta: dict) -> None:
    index = delta.get("index") or 0
    while len(calls) <= index:
        calls.append({"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
    call, function = calls[index], delta.get("function") or {}
    call["id"] = delta.get("id") or call["id"] or f"call_{index}_{time.monotonic_ns()}"
    if extra := delta.get("extra_content"):
        call["extra_content"] = extra
    call["function"]["name"] += function.get("name") or ""
    call["function"]["arguments"] += function.get("arguments") or ""


def _request(
    model: Model, messages: list[dict], tools: list[dict], temperature: float, must_call: bool, thinking: bool
) -> dict:
    body = {
        "model": model.name,
        "messages": _for_provider(messages, model),
        "temperature": temperature,
        "max_tokens": 2048,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    if tools:
        body |= {"tools": tools, "tool_choice": "required" if must_call else "auto"}
    if not thinking:
        # The best model decides as well without it, and answers in about 1 second, not 7.
        body |= model.options
    return body


def _read_line(line: str, reply: Reply) -> str:
    """Add one line of the streamed answer to the reply. Returns the new text in it."""
    if not line.startswith("data:") or line[5:].strip() == "[DONE]":
        return ""
    chunk, new = json.loads(line[5:]), ""
    if usage := chunk.get("usage"):
        reply.tokens_in = usage.get("prompt_tokens") or 0
        reply.tokens_out = usage.get("completion_tokens") or 0
    for choice in chunk.get("choices") or []:
        delta = choice.get("delta") or {}
        for call in delta.get("tool_calls") or []:
            merge_tool_call(reply.tool_calls, call)
        new += delta.get("content") or ""
    reply.text += new
    return new


async def stream(
    messages: list[dict],
    tools: list[dict],
    *,
    temperature: float = 0,
    must_call: bool = False,
    longest_queue: float | None = None,
) -> AsyncIterator[str | Reply]:
    """Yield text as it arrives, then one Reply. Falls back only if nothing was shown yet."""
    problem = "no model configured"
    router, tried, began = get_router(), set(), time.monotonic()
    queue = get_settings().llm_queue_seconds if longest_queue is None else longest_queue
    while (left := began + GIVE_UP_SECONDS - time.monotonic()) > 1 and (model := router.choose(tried, queue)):
        tried.add(model)
        reply = Reply(model=model.name)
        thinking = model.thinks and bool(tools)
        body = _request(model, messages, tools, temperature, must_call, thinking)
        try:
            awake, reply.queued = not router.is_resting(model), router.start(model)
            if reply.queued:
                await asyncio.sleep(reply.queued)
                queue, began = queue - reply.queued, began + reply.queued
                if awake and router.is_resting(model):  # it failed for somebody else while we queued
                    continue
            # A model that thinks may be silent for long, but only if it is the first one we ask.
            silence = SLOW if thinking and len(tried) == 1 else min(QUICK, left)
            async for line in post(model, body, silence):
                if text := _read_line(line, reply):
                    yield text
            if reply.text.strip() or reply.tool_calls:
                router.worked(model)
                yield reply
                return
            problem = f"{model.name}: empty reply"
            router.failed(model)
        except (httpx2.HTTPError, json.JSONDecodeError) as error:
            response = error.response if isinstance(error, httpx2.HTTPStatusError) else None
            status = response.status_code if response is not None else ""
            problem = f"{model.name}: {type(error).__name__} {status}".strip()
            router.failed(model, response)
            if reply.text:
                raise LLMError(problem) from error
        log.warning("LLM attempt failed: %s", problem)
    raise LLMError(problem)
