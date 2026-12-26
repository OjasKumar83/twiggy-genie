"""One turn of conversation: the user's message in, a stream of events out.

Event names and data are the contract with the web app: tool_start, tool_end, text, cart, preview,
order, error, done.
"""

import json
import time
from collections.abc import AsyncIterator

from anyio import to_thread

from app.agent import gate, llm, memory, prompt, tools
from app.db.models import User

MAX_STEPS = 8
Event = tuple[str, dict]


class Turn:
    def __init__(self, user: User, text: str):
        self.user = user
        self.text = text
        self.stats = {"llm_calls": 0, "tool_calls": 0, "tokens_in": 0, "tokens_out": 0, "model": ""}
        self.reply = ""
        self.needs_preview = False  # the cart changed and the user has not seen the new bill yet
        self.placed = False
        self.checked_order = False  # looked at an earlier order, so "your order is placed" may be true

    async def run(self) -> AsyncIterator[Event]:
        started = time.monotonic()
        self.memory = await to_thread.run_sync(memory.load, self.user.id)
        pending, self.memory.pending = self.memory.pending, None  # a yes only counts straight after a preview
        self.history = self.memory.messages
        self.history.append({"role": "user", "content": self.text})
        try:
            async with tools.open_toolbox(self.user, self.memory, self.text) as self.box:
                # Handled inside the connection: outside it, the error arrives wrapped in a group.
                try:
                    if pending and gate.is_clear_yes(self.text):
                        async for event in self._place(pending):
                            yield event
                    async for event in self._converse():
                        yield event
                except llm.LLMError:
                    yield self._explain_failure()
                if gate.claims_order_placed(self.reply) and not (self.placed or self.checked_order):
                    correction = "\n\nTo be clear, nothing is ordered yet."
                    self.history.append({"role": "assistant", "content": correction.strip()})
                    yield "text", {"delta": correction}
                if self.needs_preview:
                    async for event in self._preview():
                        yield event
        finally:
            await to_thread.run_sync(memory.save, self.user.id, self.memory)
        yield "done", self.stats | {"seconds": round(time.monotonic() - started, 2)}

    def _explain_failure(self) -> Event:
        if self.placed:
            return "text", {"delta": "Your order is placed. You can follow it on the Orders page."}
        return "error", {"message": "Genie is having trouble replying. Your cart is safe. Please try again."}

    async def _converse(self) -> AsyncIterator[Event]:
        """Let the model think and call tools until it answers in words."""
        usual = await to_thread.run_sync(memory.usual_orders, self.user, self.memory)
        definitions = [] if self.placed or self.memory.pending else await self.box.definitions()
        for step in range(MAX_STEPS):
            _, cart = await self.box.call("view_cart", {})
            system = {"role": "system", "content": prompt.build_system(self.user, cart, usual, self.text)}
            available = definitions if step < MAX_STEPS - 1 else []  # the last step must answer
            answer = llm.Reply()
            async for part in llm.stream([system, *self.history], available):
                if isinstance(part, str):
                    yield "text", {"delta": part}
                else:
                    answer = part
            self.stats["llm_calls"] += 1
            self.stats["tokens_in"] += answer.tokens_in
            self.stats["tokens_out"] += answer.tokens_out
            self.stats["model"] = answer.model
            self.reply += answer.text
            if not answer.tool_calls:
                self.history.append({"role": "assistant", "content": answer.text})
                return

            results = []
            for call in answer.tool_calls:
                async for event in self._run_tool(call, results):
                    yield event
            # Saved together, so that an interrupted turn never leaves a call without its result.
            message = {"role": "assistant", "content": answer.text, "tool_calls": answer.tool_calls}
            self.history += [message, *results]

    async def _run_tool(self, call: dict, results: list[dict]) -> AsyncIterator[Event]:
        name = call["function"]["name"]
        try:
            args = json.loads(call["function"]["arguments"] or "{}")
            if not isinstance(args, dict):
                raise ValueError("arguments must be an object")
        except ValueError as error:
            call["function"]["arguments"] = "{}"  # broken JSON in the history would break later requests
            content = f"INVALID_ARGUMENTS: {error}"
            results.append({"role": "tool", "tool_call_id": call["id"], "content": content})
            return
        yield "tool_start", {"id": call["id"], "tool": name, "label": tools.label(name, args, self.memory)}
        ok, result = await self.box.call_for_model(name, args)
        self.stats["tool_calls"] += 1
        yield "tool_end", {"id": call["id"], "ok": ok, "summary": tools.summary(name, ok, result)}
        self.checked_order = self.checked_order or (ok and name in ("track_order", "cancel_order"))
        if ok and name in tools.CART_TOOLS:
            self.memory.pending = None  # the bill on screen is out of date
            self.needs_preview = bool(result["items"])
            yield "cart", result
        if ok and name == "preview_order":
            yield self._show_preview(result)
        content = tools.for_model(name, result)
        results.append({"role": "tool", "tool_call_id": call["id"], "content": content})

    def _show_preview(self, result: dict) -> Event:
        shown = {k: result[k] for k in ("cart", "delivery_address", "eta_minutes", "warnings")}
        self.memory.pending = {"id": result["confirmation_id"], "preview": shown | {"second_ask": False}}
        self.needs_preview = False
        return "preview", shown | {"second_ask": False}

    async def _preview(self) -> AsyncIterator[Event]:
        """The model changed the cart but forgot the bill. Show it anyway."""
        limit = {"max_total": self.box.stated_limit} if self.box.stated_limit is not None else {}
        ok, result = await self.box.call("preview_order", limit)
        self.stats["tool_calls"] += 1
        if ok:
            yield self._show_preview(result)

    async def _place(self, pending: dict) -> AsyncIterator[Event]:
        """The user said yes to the bill on screen. Only this method can place an order."""
        call_id = f"confirm_{time.monotonic_ns()}"
        yield "tool_start", {"id": call_id, "tool": "place_order", "label": "Placing your order"}
        ok, result = await self.box.call("place_order", {"confirmation_id": pending["id"]})
        self.stats["tool_calls"] += 1
        self.placed = ok and result["result"] == "order_placed"
        if self.placed:
            note = "Order placed"
        else:
            note = "This one needs a second yes" if ok else tools.summary("place_order", ok, result)
        yield "tool_end", {"id": call_id, "ok": self.placed, "summary": note}
        if self.placed:
            _, cart = await self.box.call("view_cart", {})
            yield "order", result["order"]
            yield "cart", cart
        elif ok:
            # Above ₹2,000 or over budget: hold the new id and wait for another yes.
            again = pending["preview"] | {"second_ask": True}
            self.memory.pending = {"id": result["confirmation_id"], "preview": again}
            yield "preview", again
        call = {"id": call_id, "type": "function", "function": {"name": "place_order", "arguments": "{}"}}
        self.history += [
            {"role": "assistant", "content": "", "tool_calls": [call]},
            {"role": "tool", "tool_call_id": call_id, "content": tools.for_model("place_order", result)},
        ]
