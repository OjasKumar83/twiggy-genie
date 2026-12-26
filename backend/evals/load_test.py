"""Many people using Twiggy at once: how fast is it, and does anything fail?

    python -m evals.load_test --url http://localhost:8000 --users 100 --seconds 30

Half the people use the website and half are AI apps on the MCP server. Everyone browses, fills a cart, gets a
bill and orders, again and again, pausing --think seconds between steps. No language model is involved.
With --chat, everybody talks to Genie instead. That spends the server's model limit, unless it has no keys.
It creates real accounts and orders, so point it at a test copy. That copy needs a high SIGNUPS_PER_HOUR.
"""

import argparse
import asyncio
import json
import random
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import suppress
from uuid import uuid4

import httpx2

CITIES = ("Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune")
WISHES = ("dosa", "paneer", "spicy veg under 400", "biryani", "something sweet", "noodles", "thali", None)
HOME = ("/auth/me", "/cart", "/saved", "/offers", "/orders", "/restaurants?limit=100&include_closed=true")
WHOLE_PAGE = "web home page"  # how long all of HOME took together
Times = dict[str, list[float]]
Result = tuple[Times, dict[str, int]]


class TimeIsUp(Exception):
    """Every request that was started is counted, but nobody starts another one."""


class Person:
    def __init__(self, http: httpx2.AsyncClient, times: Times, errors: dict[str, int], think: float):
        self.http, self.times, self.errors, self.think = http, times, errors, think
        self.end = float("inf")
        self.city = random.choice(CITIES)
        self.headers: dict[str, str] = {}

    async def ask(self, name: str, method: str, path: str, **args) -> dict | list | None:
        answer = await self.send(name, method, path, **args)
        await self.pause()
        return answer

    async def send(self, name: str, method: str, path: str, **args) -> dict | list | None:
        """One timed request. A rule saying no (409) is an answer; a 5xx or a timeout is an error."""
        started = time.perf_counter()
        try:
            response = await self.http.request(method, path, headers=self.headers, **args)
            failed = response.status_code >= 500 or response.status_code == 429
            why = str(response.status_code)
        except httpx2.HTTPError as error:
            failed, why = True, type(error).__name__
        self.times[name].append(time.perf_counter() - started)
        if failed:
            self.errors[f"{name}: {why}"] += 1
        return None if failed else response.json()

    async def pause(self) -> None:
        if time.monotonic() > self.end:
            raise TimeIsUp
        await asyncio.sleep(random.uniform(0.5, 1.5) * self.think)


class Visitor(Person):
    """Uses the website's API."""

    async def arrive(self) -> None:
        body = {
            "name": "Load", "email": f"{uuid4().hex}@example.com", "password": uuid4().hex,
            "diet": "nonveg", "city": self.city,
        }  # fmt: skip
        await self.ask("web sign-up", "POST", "/api/auth/signup", json=body)
        login = {"email": body["email"], "password": body["password"]}
        token = await self.ask("web sign-in", "POST", "/api/auth/token", json=login)
        self.headers = {"Authorization": f"Bearer {token['access_token']}"} if token else {}

    async def open_home(self) -> None:
        """The website asks for everything on its home page at once."""
        started = time.perf_counter()
        await asyncio.gather(*(self.send("web home requests", "GET", f"/api{path}") for path in HOME))
        self.times[WHOLE_PAGE].append(time.perf_counter() - started)
        await self.pause()

    async def order(self) -> None:
        await self.open_home()
        wish = random.choice(WISHES)
        found = await self.ask(
            "web search", "GET", "/api/restaurants", params={"query": wish} if wish else {}
        )
        if not found or not found["restaurants"]:
            return
        restaurant = random.choice(found["restaurants"])
        await self.ask("web menu", "GET", f"/api/restaurants/{restaurant['restaurant_id']}/menu")
        dish = random.choice(restaurant["matching_dishes"])["dish_id"]
        await self.ask("web add", "POST", "/api/cart/items", json={"dish_id": dish, "replace_cart": True})
        await self.ask("web cart", "GET", "/api/cart")
        bill = await self.ask("web bill", "POST", "/api/cart/preview")
        if bill and "confirmation_id" in bill:
            confirmation = {"confirmation_id": bill["confirmation_id"]}
            await self.ask("web order", "POST", "/api/orders", json=confirmation)
        await self.ask("web my orders", "GET", "/api/orders")


class Talker(Visitor):
    """Orders by chatting with Genie."""

    async def say(self, name: str, message: str, dish_id: str | None = None) -> dict[str, dict]:
        """One message. Returns the last event of each kind."""
        started, events, kind = time.perf_counter(), {}, ""
        body = {"message": message, "dish_id": dish_id}
        try:
            async with self.http.stream("POST", "/api/chat", headers=self.headers, json=body) as response:
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        kind = line[6:].strip()
                    elif line.startswith("data:"):
                        events[kind] = json.loads(line[5:])
            if response.status_code != 200 or "error" in events:
                self.errors[f"{name}: {events.get('error', response.status_code)}"] += 1
        except httpx2.HTTPError as error:
            self.errors[f"{name}: {type(error).__name__}"] += 1
        self.times[name].append(time.perf_counter() - started)
        await self.pause()
        return events

    async def order(self) -> None:
        cards = (await self.say("genie wish", random.choice(WISHES) or "I am hungry")).get("options")
        if not cards:
            return
        dish = random.choice(cards["dishes"])
        picked = await self.say("genie pick", dish["name"], dish["dish_id"])
        if "preview" in picked and "order" not in await self.say("genie yes", "yes"):
            self.errors["genie yes: no order"] += 1


class AiApp(Person):
    """Uses the MCP server, as the hidden tests do."""

    async def arrive(self) -> None:
        profile = {"diet": "nonveg", "allergens": [], "city": self.city, "budget": 500}
        made = await self.ask("mcp test token", "POST", "/api/eval/token", json=profile)
        self.headers = {"Accept": "application/json, text/event-stream"}
        if made:
            self.headers["Authorization"] = f"Bearer {made['token']}"

    async def tool(self, tool: str, **args) -> dict | None:
        call = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": args},
        }
        answer = await self.ask(f"mcp {tool}", "POST", "/mcp", json=call)
        return ((answer or {}).get("result") or {}).get("structuredContent")

    async def order(self) -> None:
        wish = random.choice(WISHES)
        found = await self.tool("search_restaurants", **({"query": wish} if wish else {}))
        if not found or not found["restaurants"]:
            return
        restaurant = random.choice(found["restaurants"])
        await self.tool("get_menu", restaurant_id=restaurant["restaurant_id"])
        dish = random.choice(restaurant["matching_dishes"])["dish_id"]
        await self.tool("add_to_cart", dish_id=dish, replace_cart=True)
        bill = await self.tool("preview_order")
        if bill:
            await self.tool("place_order", confirmation_id=bill["confirmation_id"])
        await self.tool("track_order")


async def _crowd(
    url: str, people: int, seconds: float, think: float, chat: bool
) -> tuple[Times, dict[str, int]]:
    times: Times = defaultdict(list)
    errors: dict[str, int] = defaultdict(int)
    most = people * len(HOME)
    limits = httpx2.Limits(max_connections=most, max_keepalive_connections=most)
    async with httpx2.AsyncClient(base_url=url, timeout=30, limits=limits) as http:
        end = time.monotonic() + seconds

        async def live(person: Person) -> None:
            await asyncio.sleep(random.uniform(0, min(2, seconds / 4)))
            person.end = end
            with suppress(TimeIsUp):
                await person.arrive()
                while True:
                    await person.order()

        crowd = [
            (Talker if chat else Visitor if n % 2 else AiApp)(http, times, errors, think)
            for n in range(people)
        ]
        await asyncio.gather(*(live(p) for p in crowd))
    return dict(times), dict(errors)


def _process(args: tuple[str, int, float, float, bool]) -> Result:
    return asyncio.run(_crowd(*args))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--users", type=int, default=100)
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--think", type=float, default=1.0, help="average pause between a person's steps")
    parser.add_argument("--processes", type=int, default=4, help="so that this script is not the slow part")
    parser.add_argument("--chat", action="store_true", help="everybody talks to Genie")
    a = parser.parse_args()

    share = [len(range(n, a.users, a.processes)) for n in range(a.processes)]
    with ProcessPoolExecutor(a.processes) as pool:
        parts = list(pool.map(_process, [(a.url, n, a.seconds, a.think, a.chat) for n in share if n]))
    times: Times = defaultdict(list)
    errors: dict[str, int] = defaultdict(int)
    for part_times, part_errors in parts:
        for name, values in part_times.items():
            times[name] += values
        for name, count in part_errors.items():
            errors[name] += count

    def row(name: str, values: list[float]) -> str:
        values = sorted(values)
        at = [values[min(len(values) - 1, int(len(values) * p))] * 1000 for p in (0.5, 0.95, 0.99)]
        return f"{name:24}{len(values):8}" + "".join(f"{ms:9.0f}" for ms in at)

    everything = [t for name, values in times.items() if name != WHOLE_PAGE for t in values]
    print(f"{a.users} people, {a.think:g} s between steps, {a.seconds:g} s")
    print(f"{'milliseconds':24}{'count':>8}{'median':>9}{'95%':>9}{'99%':>9}")
    for name in sorted(times):
        print(row(name, times[name]))
    print(row("everything", everything))
    rate = len(everything) / a.seconds
    print(f"{rate:.0f} requests a second, {sum(errors.values())} errors", dict(errors) or "")


if __name__ == "__main__":
    main()
