"""Everything Genie knows, in one typed LangGraph state.

The first block is saved after every turn, so a reload or a restart loses nothing. The second block exists
only while one message is being answered.
"""

from collections import Counter
from typing import Literal, TypedDict

from sqlalchemy import select

from app.db.models import ChatState, Order, User
from app.db.session import session_scope
from app.domain import guardrails, menus

KEEP_MESSAGES = 40  # shown again after a reload
SUMMARISE_AFTER = 16  # once this many messages are not yet in the summary...
RECENT = 8  # ...fold in all but the newest ones


class Saved(TypedDict, total=False):
    messages: list[dict]  # {"role", "text"}, and for Genie also what it showed: "options" or "order"
    summary: str  # older messages, folded together by the model
    summarised: int  # how many of `messages` the summary already covers
    limit: int | None  # "under 500" stays in force until the user gives another limit
    avoid: list[str]  # allergens for this chat only. The user's own allergies are saved in their profile
    diet: Literal["", "jain"]  # for this chat only, such as food for a Jain friend
    notes: list[str]  # lasting facts, such as "dad cannot eat spicy food"
    options: list[dict]  # the numbered dish cards on screen
    shown: list[str]  # dish ids already offered, so "show more" brings new ones
    search: dict  # the search behind those cards
    quantity: int  # how many the user wanted of the dish they are choosing
    bill: dict | None  # {"id", "preview", "for_group"}: counts only for the very next message
    offer: dict | None  # dishes waiting for a yes: to a new cart, or to a higher limit ("new_limit")
    group: Literal["", "wanted", "open"]  # wanted: asked for, but there is no restaurant yet
    chosen_by_genie: dict[str, int]  # cart lines the user never named or turned down, so they may go
    before: list[dict] | None  # the cart before the last change, for "undo"
    reply_in: str  # the language the user writes in
    suggestions: list[str]  # quick replies under the last message


class State(Saved, total=False):
    text: str
    tapped: str | None  # the dish card the user pressed
    limit_said_now: bool
    noted: str  # what Genie already said in this turn about an allergy or a diet
    turned_down: str | None  # the dish in the cart that the user just said no to
    declined: bool  # the user just said no to what was on screen
    cart: dict
    calls: list[dict]  # what the model decided to do
    exchange: list[dict]  # the model's tool calls and results within this turn
    rounds: int
    cart_changed: bool
    group_shown: dict | None  # the group order that was just opened or checked
    bill_for_group: bool  # the next bill is for the group order, not for the cart
    new_cards: bool
    outcome: list[dict]  # what really happened, for the wording step
    reply: str
    order: dict | None
    checked_order: bool
    no_model: bool  # none could answer this message


SAVED_KEYS = tuple(Saved.__annotations__)


def fresh() -> Saved:
    return Saved(
        messages=[], summary="", summarised=0, limit=None, avoid=[], diet="", notes=[], options=[], shown=[],
        search={}, quantity=1, bill=None, offer=None, group="", chosen_by_genie={}, before=None,
        reply_in="English", suggestions=[],
    )  # fmt: skip


def load(user_id: str) -> Saved:
    with session_scope() as db:
        row = db.get(ChatState, user_id)
        known = {k: v for k, v in row.data.items() if k in SAVED_KEYS} if row else {}
    if any("text" not in m for m in known.get("messages", [])):
        known = {}  # written by an older version
    return fresh() | known


def save(user_id: str, state: State) -> None:
    kept = {k: state[k] for k in SAVED_KEYS}
    extra = max(0, len(kept["messages"]) - KEEP_MESSAGES)
    kept["messages"] = kept["messages"][extra:]
    kept["summarised"] = max(0, kept["summarised"] - extra)
    with session_scope() as db:
        db.merge(ChatState(user_id=user_id, data=kept))


def clear(user_id: str) -> None:
    with session_scope() as db:
        if row := db.get(ChatState, user_id):
            db.delete(row)


def add_summary(user_id: str, summary: str, covers: list[dict]) -> None:
    """Store a finished summary, unless the conversation was cleared while it was being written."""
    with session_scope() as db:
        row = db.get(ChatState, user_id, with_for_update=True)
        if row is None:
            return
        messages = row.data.get("messages", [])
        # Older messages may have been dropped since, so find where the covered part ends now.
        end = next((i + 1 for i in range(len(messages) - 1, -1, -1) if messages[i] == covers[-1]), None)
        if end:
            row.data = row.data | {"summary": summary, "summarised": end}


def usual_orders(user: User, limit: int = 3) -> list[dict]:
    """The dishes this user orders most that are still safe and available, for "my usual"."""
    with session_scope() as db:
        orders = db.scalars(
            select(Order.items)
            .where(Order.user_id == user.id, Order.cancelled_at.is_(None))
            .order_by(Order.placed_at.desc())
            .limit(30)
        )
        times = Counter(line["dish_id"] for items in orders for line in items)
        found = []
        for dish_id, count in times.most_common(10):
            dish, restaurant = menus.dish(dish_id) or (None, None)
            if dish and restaurant.is_open and guardrails.is_safe(user, dish):
                found.append({"dish": dish.name, "restaurant": restaurant.name, "times": count})
        return found[:limit]
