"""What Genie remembers: the conversation, dishes it has seen, and the user's usual orders."""

from collections import Counter
from dataclasses import asdict, dataclass, field

from sqlalchemy import select

from app.db.models import ChatState, Dish, Order, User
from app.db.session import session_scope
from app.domain import guardrails

MAX_MESSAGES = 40
MAX_SEEN = 400
OLD_RESULT_CHARS = 400


@dataclass
class Memory:
    messages: list[dict] = field(default_factory=list)
    # The preview on screen: {"id", "second", "preview"}. Valid only for the user's next message.
    pending: dict | None = None
    # dish_id -> [name, allergens] for every dish a tool has shown, so invented ids can be refused.
    seen: dict[str, list] = field(default_factory=dict)
    # Allergens mentioned in the chat ("no peanuts"), on top of the profile.
    avoid: list[str] = field(default_factory=list)
    # True once the user has been asked about replacing a cart from another restaurant.
    may_replace_cart: bool = False


def load(user_id: str) -> Memory:
    with session_scope() as db:
        row = db.get(ChatState, user_id)
        return Memory(**row.data) if row else Memory()


def save(user_id: str, memory: Memory) -> None:
    memory.messages = _trim(memory.messages)
    memory.seen = dict(list(memory.seen.items())[-MAX_SEEN:])
    with session_scope() as db:
        db.merge(ChatState(user_id=user_id, data=asdict(memory)))


def clear(user_id: str) -> None:
    with session_scope() as db:
        if row := db.get(ChatState, user_id):
            db.delete(row)


def _trim(messages: list[dict]) -> list[dict]:
    """Keep recent turns, always starting at a user message, and shorten tool results of past turns."""
    kept = messages[-MAX_MESSAGES:]
    while kept and kept[0]["role"] != "user":
        kept = kept[1:]
    return [
        m | {"content": m["content"][:OLD_RESULT_CHARS] + " ...(shortened)"}
        if m["role"] == "tool" and len(m["content"]) > OLD_RESULT_CHARS + 20
        else m
        for m in kept
    ]


def usual_orders(user: User, memory: Memory, limit: int = 3) -> list[str]:
    """The dishes this user orders most that are still safe and available, for "my usual"."""
    with session_scope() as db:
        orders = db.scalars(
            select(Order)
            .where(Order.user_id == user.id, Order.cancelled_at.is_(None))
            .order_by(Order.placed_at.desc())
            .limit(30)
        )
        times = Counter(line["dish_id"] for order in orders for line in order.items)
        lines = []
        for dish_id, count in times.most_common(10):
            dish = db.get(Dish, dish_id)
            if dish and dish.restaurant.is_open and guardrails.is_safe(user, dish):
                memory.seen[dish.id] = [dish.name, dish.allergens]
                lines.append(f"{dish.name} from {dish.restaurant.name} (dish_id {dish.id}), ordered {count}x")
        return lines[:limit]
