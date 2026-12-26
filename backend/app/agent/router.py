"""Chooses which model answers: the best-ranked one that is free right now.

Every model has a rank in .env (LLM_MODELS__1 is the best). A request goes to the first model that is healthy
and has room under its provider's limit, so a busy minute spills over to the next model instead of queueing.
A model that fails rests: one minute, then two, four, and so on up to an hour.
"""

import time
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache

import httpx2

from app.config import get_settings

DAY = 24 * 60 * 60
FIRST_REST, LONGEST_REST = 60, 60 * 60
# Waiting this long for a better model is worth it; longer is not.
PATIENCE_SECONDS = 1.0
# When every model is resting, one message at a time tries again. The others get simple answers at once.
PROBE_SECONDS = 5
# These say "your account", not "this model": a wrong key, no credit left, or too many requests.
ACCOUNT_PROBLEMS = {401, 402, 403, 429}


@dataclass(frozen=True)
class Model:
    provider: str
    name: str
    url: str
    key: str = field(repr=False)
    per_minute: int
    per_day: int
    limit_group: str  # models with the same group share one limit
    options: dict = field(compare=False, hash=False)
    thinks: bool = False


class Budget:
    """Counts requests against one limit. Kept in memory, because Twiggy runs as one process for each copy."""

    def __init__(self, per_minute: int, per_day: int = 0):
        self.gap = 60 / per_minute
        # A conversation needs several quick calls in a row, so allow a short burst.
        self.burst = max(1, min(5, per_minute // 3))
        self.per_day = per_day
        self._next = 0.0
        self._today: deque[float] = deque()

    def wait(self, now: float) -> float:
        """Seconds until the next request may start."""
        while self._today and now - self._today[0] > DAY:
            self._today.popleft()
        if self.per_day and len(self._today) >= self.per_day:
            return self._today[0] + DAY - now
        return max(0.0, self._next - now)

    def take(self, now: float) -> float:
        wait = self.wait(now)
        self._next = max(self._next, now - self.burst * self.gap) + self.gap
        if self.per_day:
            self._today.append(now)
        return wait


class Router:
    def __init__(self, models: list[Model]):
        self.models = models
        self._budgets: dict[str, Budget] = {}
        self._rests: dict[str, tuple[int, float]] = {}  # model or group: failures in a row, resting until
        self._next_probe = 0.0

    def _budget(self, model: Model) -> Budget:
        return self._budgets.setdefault(model.limit_group, Budget(model.per_minute, model.per_day))

    @staticmethod
    def _own(model: Model) -> str:
        return f"{model.provider}:{model.name}"

    def rest(self, model: Model, now: float) -> float:
        """Seconds until this model, or the account it belongs to, has rested after a failure."""
        return max(
            0.0, *(self._rests.get(k, (0, 0.0))[1] - now for k in (self._own(model), model.limit_group))
        )

    def is_resting(self, model: Model) -> bool:
        return self.rest(model, time.monotonic()) > PATIENCE_SECONDS

    def choose(self, tried: set[Model], longest_queue: float = 8) -> Model | None:
        """The best model that is free, or else the one with the shortest queue. None if that is too long."""
        now = time.monotonic()
        open_to_us = [
            (self._budget(m).wait(now), m)
            for m in self.models
            if m not in tried and self._budget(m).wait(now) <= longest_queue
        ]
        awake = [(wait, m) for wait, m in open_to_us if not self.is_resting(m)]
        for wait, model in awake:
            if wait <= PATIENCE_SECONDS:
                return model
        if awake:
            return min(awake, key=lambda w: w[0])[1]
        if open_to_us and now >= self._next_probe:
            self._next_probe = now + PROBE_SECONDS
            return min((self.rest(m, now), n, m) for n, (_, m) in enumerate(open_to_us))[2]
        return None

    def start(self, model: Model) -> float:
        """Count one request and return how long to wait before sending it."""
        return self._budget(model).take(time.monotonic())

    def worked(self, model: Model) -> None:
        self._rests.pop(self._own(model), None)
        self._rests.pop(model.limit_group, None)

    def failed(self, model: Model, response: httpx2.Response | None = None) -> None:
        account = response is not None and response.status_code in ACCOUNT_PROBLEMS
        key = model.limit_group if account else self._own(model)
        fails = self._rests.get(key, (0, 0.0))[0] + 1
        rest = min(FIRST_REST * 2 ** (fails - 1), LONGEST_REST)
        asked = response.headers.get("retry-after", "") if response is not None else ""
        if asked.isdigit():
            rest = min(max(int(asked), 1), LONGEST_REST)
        self._rests[key] = (fails, time.monotonic() + rest)


def configured() -> list[Model]:
    """Every model from .env in order of rank, also those whose provider has no key yet."""
    settings = get_settings()
    found = []
    for provider_name, model_name in settings.ranked_models:
        p = settings.llm[provider_name]
        found.append(
            Model(
                provider=provider_name,
                name=model_name,
                url=p.url,
                key=p.key,
                per_minute=p.per_minute,
                per_day=p.per_day,
                limit_group=f"{provider_name}:{model_name}" if p.per_model else provider_name,
                options=p.options,
                thinks=settings.llm_thinking or model_name in settings.thinking_models,
            )
        )
    return found


@lru_cache
def get_router() -> Router:
    return Router([m for m in configured() if m.key])
