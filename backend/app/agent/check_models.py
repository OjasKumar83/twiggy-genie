"""Try every model in .env once:  python -m app.agent.check_models

Run it after changing a key or a model name. It never prints a key.
"""

import asyncio
import json
import time

from app.agent import llm
from app.agent.actions import definitions


async def check(model: llm.Model) -> str:
    """Ask for something only a tool call can answer, as Genie does."""
    body = {
        "model": model.name,
        "messages": [{"role": "user", "content": "Show me something spicy under 300 rupees"}],
        "max_tokens": 1024,
        "stream": True,
        "tools": definitions(),
        "tool_choice": "required",
    }
    if not model.thinks_with_tools:
        body |= llm._thinking_off(model.base_url)
    started, calls = time.monotonic(), []
    try:
        async for line in llm._post(model, body, llm.SLOW):
            if line.startswith("data:") and line[5:].strip() != "[DONE]":
                for choice in json.loads(line[5:]).get("choices") or []:
                    for call in (choice.get("delta") or {}).get("tool_calls") or []:
                        llm._merge_tool_call(calls, call)
    except Exception as error:
        status = getattr(getattr(error, "response", None), "status_code", "")
        hint = {401: "check the key", 403: "check the key", 404: "check the name", 429: "limit reached"}
        return f"FAILED   {model.name}: {type(error).__name__} {status} {hint.get(status, '')}".rstrip()
    if not calls:
        return f"FAILED   {model.name}: answered, but did not use a tool"
    return f"WORKING  {model.name}: {time.monotonic() - started:.1f}s, chose {calls[0]['function']['name']}"


async def main() -> None:
    print("In the order Genie tries them:")
    for model in llm.models():
        print(await check(model) if model.key else f"NO KEY   {model.name}")


if __name__ == "__main__":
    asyncio.run(main())
