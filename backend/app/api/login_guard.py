"""Slows down password guessing. Kept in memory, because Twiggy runs as one process for each copy."""

import time
from collections import defaultdict, deque

from app.domain.errors import DomainError

WINDOW_SECONDS = 15 * 60
PER_ACCOUNT = 8  # wrong passwords for one account from one address
PER_ADDRESS = 40  # wrong passwords from one address, over all accounts

_failures: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def _keys(ip: str, email: str) -> list[tuple[tuple[str, str], int]]:
    # The account limit includes the address, so a stranger cannot lock someone else out of their account.
    return [((ip, email.strip().lower()), PER_ACCOUNT), ((ip, ""), PER_ADDRESS)]


def check(ip: str, email: str) -> None:
    now = time.monotonic()
    for key, limit in _keys(ip, email):
        recent = _failures.get(key)
        while recent and now - recent[0] > WINDOW_SECONDS:
            recent.popleft()
        if recent is not None and not recent:
            del _failures[key]
        elif recent and len(recent) >= limit:
            raise DomainError(
                "TOO_MANY_TRIES", "Too many wrong passwords. Please wait 15 minutes and try again."
            )


def failed(ip: str, email: str) -> None:
    for key, _ in _keys(ip, email):
        _failures[key].append(time.monotonic())


def succeeded(ip: str, email: str) -> None:
    _failures.pop(_keys(ip, email)[0][0], None)
