"""Slows down password guessing."""

from app.api.rate_limit import Window
from app.domain.errors import DomainError

PER_ACCOUNT = 8  # wrong passwords for one account from one address
PER_ADDRESS = 40  # wrong passwords from one address, over all accounts

_failures = Window(15 * 60)


def _account(ip: str, email: str) -> tuple[str, str]:
    # Includes the address, so a stranger cannot lock someone else out of their account.
    return ip, email.strip().lower()


def check(ip: str, email: str) -> None:
    if _failures.count(_account(ip, email)) >= PER_ACCOUNT or _failures.count((ip,)) >= PER_ADDRESS:
        raise DomainError("TOO_MANY_TRIES", "Too many wrong passwords. Please wait 15 minutes and try again.")


def failed(ip: str, email: str) -> None:
    _failures.add(_account(ip, email))
    _failures.add((ip,))


def succeeded(ip: str, email: str) -> None:
    _failures.clear(_account(ip, email))
