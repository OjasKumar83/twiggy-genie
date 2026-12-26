"""Users, passwords and tokens."""

from datetime import UTC, datetime, timedelta
from types import EllipsisType
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import EndedToken, User, new_id, utcnow
from app.domain.delivery import normalise_city, pin_for
from app.domain.errors import DomainError
from app.domain.guardrails import normalise_allergens, normalise_diet

Audience = Literal["twiggy-web", "twiggy-mcp"]
ISSUER = "twiggy"
# OWASP's recommended Argon2id cost. The library's default needs 64 MB and 4 threads for each password, so ten
# people signing in at once would take a third of a small server's memory.
_hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
_DUMMY_HASH = _hasher.hash("timing-equaliser")


def create_user(
    db: Session,
    *,
    diet: str,
    allergens: list[str],
    city: str,
    budget: int | None = None,
    address: str | None = None,
    name: str = "Guest",
    email: str | None = None,
    password: str | None = None,
) -> User:
    city = normalise_city(city)
    email = email.strip().lower() if email else None
    if email and db.scalar(select(User.id).where(User.email == email)):
        raise DomainError("EMAIL_TAKEN", "An account with this email already exists.")
    address = address or f"City Centre, {city}"
    lat, lng = pin_for(city, address)
    user = User(
        name=name,
        email=email,
        password_hash=_hasher.hash(password) if password else None,
        diet=normalise_diet(diet),
        allergens=normalise_allergens(allergens),
        budget=budget,
        city=city,
        address=address,
        lat=lat,
        lng=lng,
    )
    db.add(user)
    db.flush()
    return user


def authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    try:
        # Always verify something, so response time does not reveal which emails exist.
        _hasher.verify(user.password_hash if user and user.password_hash else _DUMMY_HASH, password)
    except VerificationError:
        user = None
    if user is None or not user.password_hash:
        raise DomainError("INVALID_LOGIN", "Wrong email or password.")
    return user


def issue_token(user: User, audience: Audience, ttl: timedelta) -> str:
    now = utcnow()
    claims = {
        "iss": ISSUER, "sub": user.id, "aud": audience, "iat": now, "exp": now + ttl,
        "ver": user.token_version, "jti": new_id(),
    }  # fmt: skip
    return jwt.encode(claims, get_settings().jwt_secret, algorithm="HS256")


def revoke_tokens(db: Session, user: User) -> None:
    """End every session and AI connection of this user."""
    user.token_version += 1
    db.flush()


def _read_token(token: str, audience: Audience) -> dict | None:
    try:
        return jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=["HS256"],
            audience=audience,
            issuer=ISSUER,
            options={"require": ["iss", "sub", "aud", "iat", "exp", "jti"]},
        )
    except jwt.InvalidTokenError:
        return None


def end_token(db: Session, token: str, audience: Audience) -> None:
    """Stop one token from working before it expires."""
    db.execute(delete(EndedToken).where(EndedToken.expires_at < utcnow()))
    if claims := _read_token(token, audience):
        db.merge(EndedToken(jti=claims["jti"], expires_at=datetime.fromtimestamp(claims["exp"], UTC)))


def user_from_token(db: Session, token: str, audience: Audience) -> User | None:
    claims = _read_token(token, audience)
    if claims is None:
        return None
    ended = select(EndedToken.jti).where(EndedToken.jti == claims["jti"]).exists()
    user = db.scalar(select(User).where(User.id == claims["sub"], ~ended))
    return user if user and user.token_version == claims.get("ver") else None


def update_profile(
    db: Session,
    user: User,
    *,
    name: str | None = None,
    diet: str | None = None,
    allergens: list[str] | None = None,
    city: str | None = None,
    address: str | None = None,
    budget: int | EllipsisType | None = ...,
) -> User:
    """Change the fields given. None leaves a field alone, except budget, where it removes the budget."""
    if name is not None:
        user.name = name
    if diet is not None:
        user.diet = normalise_diet(diet)
    if allergens is not None:
        user.allergens = normalise_allergens(allergens)
    if city is not None and (city := normalise_city(city)) != user.city:
        user.city = city
        address = address or f"City Centre, {city}"  # the old address belongs to the old city
    if address:
        user.address = address
        user.lat, user.lng = pin_for(user.city, address)
    if budget is not ...:
        user.budget = budget
    db.flush()
    return user
