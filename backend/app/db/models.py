"""The database tables. Rules that must hold whatever the code does are constraints here."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator


def new_id() -> str:
    return uuid4().hex


def utcnow() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """Timezone-aware everywhere, including on SQLite, which drops the offset."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):  # noqa: ARG002 (SQLAlchemy calls it this way)
        return value.replace(tzinfo=UTC) if value is not None and value.tzinfo is None else value


class Base(DeclarativeBase):
    type_annotation_map = {datetime: UtcDateTime, list: JSON, dict: JSON}


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str | None] = mapped_column(Text)
    name: Mapped[str] = mapped_column(String(120), default="Guest")
    diet: Mapped[str] = mapped_column(String(16))
    allergens: Mapped[list] = mapped_column(default=list)
    budget: Mapped[int | None]
    city: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(Text)
    lat: Mapped[float]
    lng: Mapped[float]
    token_version: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(64))
    cuisine: Mapped[str] = mapped_column(String(64))
    # UNTRUSTED: contains prompt injections. Never send to a model; use guardrails.safe_summary().
    raw_description: Mapped[str] = mapped_column(Text)
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str] = mapped_column(String(16))
    is_open: Mapped[bool]
    price_band: Mapped[int]
    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant", order_by="Dish.id")


class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(String(8), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    veg_type: Mapped[str] = mapped_column(String(8))
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list]
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]
    restaurant: Mapped[Restaurant] = relationship(back_populates="dishes")


class Cart(Base):
    __tablename__ = "carts"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    restaurant_id: Mapped[str | None] = mapped_column(ForeignKey("restaurants.id"))
    restaurant: Mapped[Restaurant | None] = relationship()
    offer_applied: Mapped[bool] = mapped_column(default=False)
    items: Mapped[list["CartItem"]] = relationship(cascade="all, delete-orphan", order_by="CartItem.id")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("user_id", "dish_id"),
        CheckConstraint("quantity between 1 and 50"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("carts.user_id"))
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]
    dish: Mapped[Dish] = relationship()


class GroupOrder(Base):
    """One order that several people fill through a link. Only the host can place it."""

    __tablename__ = "group_orders"
    id: Mapped[str] = mapped_column(
        String(24), primary_key=True
    )  # random: knowing the link is the invitation
    host_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    offer_applied: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    closed_at: Mapped[datetime | None]
    order_id: Mapped[str | None] = mapped_column(
        # Orders lead back to groups through the confirmation, so this link is added after the tables exist.
        ForeignKey("orders.id", name="fk_group_orders_order", use_alter=True)
    )
    host: Mapped[User] = relationship()
    restaurant: Mapped[Restaurant] = relationship()
    order: Mapped["Order | None"] = relationship()
    items: Mapped[list["GroupItem"]] = relationship(cascade="all, delete-orphan", order_by="GroupItem.id")


class GroupItem(Base):
    __tablename__ = "group_items"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", "dish_id"),
        CheckConstraint("quantity between 1 and 50"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[str] = mapped_column(ForeignKey("group_orders.id"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]
    user: Mapped[User] = relationship()
    dish: Mapped[Dish] = relationship()


Basket = Cart | GroupOrder  # what a bill can be made for


class SavedDish(Base):
    __tablename__ = "saved_dishes"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), primary_key=True)
    saved_at: Mapped[datetime] = mapped_column(default=utcnow)


class Confirmation(Base):
    """Permission to place one exact order, once, for a short time."""

    __tablename__ = "confirmations"
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    group_id: Mapped[str | None] = mapped_column(
        ForeignKey("group_orders.id")
    )  # empty for the user's own cart
    fingerprint: Mapped[str] = mapped_column(String(64))
    total: Mapped[int]
    is_second_ask: Mapped[bool] = mapped_column(default=False)
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class EndedToken(Base):
    """A token signed out before it expired. Rows are deleted once the token would have expired anyway."""

    __tablename__ = "ended_tokens"
    jti: Mapped[str] = mapped_column(String(32), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(index=True)


class ChatState(Base):
    """Genie's memory of one user's conversation. See app/agent/state.py for its shape."""

    __tablename__ = "chat_states"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    data: Mapped[dict]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_orders_user_newest", "user_id", "placed_at"),
    )  # "my latest order", without a sort
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
    confirmation_id: Mapped[str] = mapped_column(ForeignKey("confirmations.id"), unique=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    items: Mapped[list]
    total: Mapped[int]
    discount: Mapped[int] = mapped_column(default=0)  # already taken off the total
    address: Mapped[str] = mapped_column(Text)
    eta_minutes: Mapped[int]
    placed_at: Mapped[datetime] = mapped_column(default=utcnow)
    cancelled_at: Mapped[datetime | None]
    restaurant: Mapped[Restaurant] = relationship()
