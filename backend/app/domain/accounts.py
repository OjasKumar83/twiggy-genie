"""Users, passwords and tokens."""

from datetime import timedelta
from types import EllipsisType
from typing import Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import User, utcnow
from app.domain.delivery import normalise_city, pin_for
from app.domain.errors import DomainError
from app.domain.guardrails import normalise_allergens, normalise_diet

Audience = Literal["twiggy-web", "twiggy-mcp"]
_hasher = PasswordHasher()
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
    claims = {"sub": user.id, "aud": audience, "ver": user.token_version, "exp": utcnow() + ttl}
    return jwt.encode(claims, get_settings().jwt_secret, algorithm="HS256")


def revoke_tokens(db: Session, user: User) -> None:
    """End every session and AI connection of this user."""
    user.token_version += 1
    db.flush()


def user_from_token(db: Session, token: str, audience: Audience) -> User | None:
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=["HS256"],
            audience=audience,
            options={"require": ["sub", "aud", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    user = db.get(User, claims["sub"])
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
