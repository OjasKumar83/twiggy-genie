"""Genie as a LangGraph graph.

    hear -> decide -> act -> bill -> speak -> finish
      |-> order    a clear yes to the bill on screen
      |-> accept   a yes to a new cart, or to a higher limit
      |-> act      a tapped card, "the second one" or a quick reply
      |-> finish   a clear no, or an allergy with nothing to order

`hear` is plain code and often skips the model. Otherwise the model runs twice: once to decide what to do, and
once to put what really happened into words.
"""

import json
import re
import time
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass, field

from anyio import move_on_after, to_thread
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import ValidationError

from app.agent import chips, claims, gate, listen, llm, prompt, words
from app.agent import state as memory
from app.agent.actions import ACTIONS, Action, definitions
from app.agent.hands import Hands, base_name
from app.agent.state import State
from app.agent.tools import ToolBox, ToolError, open_toolbox
from app.db.models import User
from app.db.session import session_scope
from app.domain import accounts, guardrails, query

MAX_ROUNDS = 3
# Seconds in the queue, and in all. After that, a fixed sentence now is better than a nicer one later.
WORDS_MAY_WAIT, WORDS_MAY_TAKE = 3, 5
Event = tuple[str, dict]
DIETS = ("jain", "veg", "eggetarian", "nonveg")  # strictest first. A chat can only make a profile stricter
TOOLS = definitions()
JUST_TALK = [t for t in TOOLS if t["function"]["name"] == "talk"]
NO_TALK = [t for t in TOOLS if t["function"]["name"] in ("order_dishes", "show_dishes", "swap_dish")]
NO_GROUP = [t for t in TOOLS if not t["function"]["name"].startswith("group_")]


@dataclass
class Context:
    """What the nodes need but the state should not store."""

    user: User
    box: ToolBox
    usual: list[dict]
    stats: dict = field(
        default_factory=lambda: {"llm_calls": 0, "tokens_in": 0, "tokens_out": 0, "model": "", "queued": 0}
    )

    def count(self, answer: llm.Reply) -> None:
        self.stats["llm_calls"] += 1
        self.stats["tokens_in"] += answer.tokens_in
        self.stats["tokens_out"] += answer.tokens_out
        self.stats["model"] = answer.model
        self.stats["queued"] = round(self.stats["queued"] + answer.queued, 2)


Run = Runtime[Context]


async def hear(state: State, runtime: Run) -> dict:
    """Read the cart and everything plain code can tell from the message."""
    text = chips.in_english(state["text"])
    limit = listen.total_limit(text)
    ready_made = state["tapped"] or state["text"] in state["suggestions"]
    cart = await runtime.context.box.quiet("view_cart")
    update = {
        "cart": cart,
        # A tapped card or quick reply says nothing about the user's own language.
        "reply_in": state["reply_in"] if ready_made else listen.language(state["text"], state["reply_in"]),
        "avoid": sorted({*state["avoid"], *_only_for_this_chat(text)}),
        "diet": "jain" if listen.wants_jain(text) else "" if listen.names_meat(text) else state["diet"],
        "limit": state["limit"] if limit is None else limit,
        "limit_said_now": limit is not None,
        "calls": [],
    }
    if state["tapped"]:
        shown = [o for m in state["messages"] for o in m.get("options", [])]
        card = next((o for o in reversed(shown) if o["dish_id"] == state["tapped"]), None)
        if card:
            update["options"] = [card | {"number": 1}]
            update["calls"] = [_call("pick_option", {"number": 1})]
            return update
    if not state["options"] and len(cart["items"]) == 1 and listen.turns_down_the_dish(text):
        dish = cart["items"][0]
        update |= {"turned_down": dish["dish_id"], "chosen_by_genie": {dish["dish_id"]: dish["quantity"]}}
    if waiting := _declined(state, text):
        said = words.declined(waiting, update["reply_in"])
        runtime.stream_writer(("text", {"delta": said}))
        return update | {"bill": None, "offer": None, "declined": True, "reply": said}
    if not ready_made:
        update |= await _keep_rules(State(**(state | update)), runtime)
        cart = update["cart"]
        if update.get("reply") or update["calls"]:
            return update
    if call := _understood(state | update, text, cart, update["reply_in"]):
        update["calls"] = [call]
    return update


def _only_for_this_chat(text: str) -> set[str]:
    """ "No peanuts" or "my son is allergic to nuts". The user's own allergies go into the profile instead."""
    return set(listen.allergens_to_avoid(text)) - set(listen.own_allergies(text))


def _declined(state: State, text: str) -> str | None:
    """What a clear no turns down: the bill, an offer or the dishes on screen."""
    if not gate.is_clear_no(text):
        return None
    if state["bill"]:
        return "group" if state["bill"].get("for_group") else "bill"
    if state["offer"]:
        return "offer"
    # With only dishes on screen, "cancel my order" is about an order that was placed before.
    return "cards" if state["options"] and "cancel" not in text.lower() else None


def _save_rules(user: User, allergies: list[str], diet: str | None) -> None:
    with session_scope() as db:
        accounts.update_profile(db, db.get_one(User, user.id), allergens=allergies, diet=diet)
    user.allergens, user.diet = allergies, diet or user.diet


async def _keep_rules(state: State, runtime: Run, heard: set[str] | None = None) -> dict:
    """An allergy or a diet mentioned in the chat counts from this moment. The user's own is saved in the
    profile, so the server checks it everywhere, and unsafe food leaves the cart before anything else.
    `heard` holds the allergies the model understood, however the user worded them."""
    text, user, box, emit = state["text"], runtime.context.user, runtime.context.box, runtime.stream_writer
    own, diet = listen.own_allergies(text), listen.own_diet(text)
    rules = own or diet or listen.allergens_to_avoid(text) or listen.wants_jain(text)
    if heard:
        rules = heard - {*user.allergens, *state["avoid"]}
        own, diet = [] if listen.is_about_someone_else(text) else sorted(rules), None
        state["avoid"] = sorted({*state["avoid"], *(rules - set(own))})
    if not rules:
        return {}
    new = sorted(set(own) - set(user.allergens))
    stricter = diet if diet and DIETS.index(diet) < DIETS.index(user.diet) else None
    if new or stricter:
        await to_thread.run_sync(_save_rules, user, sorted({*user.allergens, *new}), stricter)
        emit(("profile", {"diet": user.diet, "allergens": user.allergens}))
    hands = Hands(state, box, emit)
    removed = await hands.drop_unsafe(user)
    update = {"cart": state["cart"], "before": state["before"], "outcome": []}
    if not all(hands.is_allowed(o, user) for o in state["options"]):
        update["options"] = []
    if new or stricter or removed:
        update |= {"bill": None, "offer": None}
    only_a_rule = listen.is_only_a_rule(text)
    kinds = ["allergy"] * bool(new) + ["diet"] * bool(stricter)
    if only_a_rule and not kinds:
        kinds = ["known" if own or diet else "chat"]
    said_now = {*own, *listen.allergens_to_avoid(text)}
    unlabelled = sorted(said_now - guardrails.KNOWN_ALLERGENS)
    kinds += ["unlabelled"] * bool(unlabelled and (kinds or removed)) + ["removed"] * bool(removed)
    if only_a_rule and not state["cart"]["items"]:
        kinds.append("next")
    if not kinds:
        return update
    said = words.noted(
        kinds, state["reply_in"], names=", ".join(new).replace("_", " "), diet=(stricter or "").capitalize(),
        dishes=", ".join(removed), unlabelled=", ".join(unlabelled).replace("_", " "),
    )  # fmt: skip
    if only_a_rule and not state["cart"]["items"]:
        emit(("text", {"delta": said}))
        return update | {"reply": said}
    emit(("text", {"delta": f"{said}\n\n"}))
    update["noted"] = said
    if only_a_rule:  # what is left is safe, so show the bill for it
        update["calls"] = [_call("show_bill", {})]
    return update


def _understood(state: State, text: str, cart: dict, reply_in: str) -> dict | None:
    """The action, when plain code is sure what the user means. No model is asked then."""
    if number := listen.which_option(text, state["options"]):
        return _call("pick_option", {"number": number})
    if closest := listen.takes_the_closest(text, state["options"]):
        return _call("pick_option", closest)
    if tapped_chip := chips.shortcut(text, state | {"cart": cart}):
        return _call(*tapped_chip)
    if state["turned_down"]:
        what = listen.instead_of(text, base_name(cart["items"][0]["name"]))
        return None if what is None else _call("show_dishes", {"what": what})
    if state["options"] and listen.wants_others(text):
        return _call("show_more", {})
    if listen.asks_where_the_order_is(text):
        return _call("track_order", {})
    if cart["items"] and listen.only_adds_a_dessert(text):
        return _call("order_dishes", {"dishes": [{"what": "dessert"}], "as_well": True})
    if listen.asks_for_the_best_restaurant(text):
        return _call("read_restaurants", {})
    waiting_for_an_answer = state["bill"] or state["offer"] or state["options"]
    last_said = state["messages"][-1]["text"] if state["messages"] else ""
    changed_their_mind = words.is_declined(last_said) and gate.is_clear_yes(text)
    if cart["items"] and not waiting_for_an_answer and (gate.asks_to_order(text) or changed_their_mind):
        return _call("show_bill", {})  # the bill had expired, or they said no to it
    level = listen.asks_level_of_this(text)
    if level is not None and len(cart["items"]) == 1:
        return _call("talk", {"text": words.spice(cart["items"][0], level, reply_in)})
    if listen.only_wants_heat(text) and (state["options"] or not query.parse(text).hotter):
        return _call("show_dishes", {})
    return None


def after_hear(state: State) -> str:
    if state["reply"]:
        return "finish"
    if state["bill"] and not state["tapped"] and gate.is_clear_yes(state["text"]):
        return "order"
    text = chips.in_english(state["text"])
    if state["offer"] and (gate.is_clear_yes(text) or text in ("Yes, start a new cart", "Yes, raise it")):
        return "accept"
    return "act" if state["calls"] else "decide"


def _call(name: str, args: dict) -> dict:
    return {
        "id": f"own_{name}",
        "type": "function",
        "function": {"name": name, "arguments": json.dumps(args)},
    }


def must_ask(state: State) -> bool:
    """Ask or act? Code decides. Ask only if there is nothing to go on, and never twice in a row."""
    said = [m["text"] for m in state["messages"] if m["role"] == "assistant"]
    just_asked = bool(said) and said[-1].rstrip().endswith("?")
    nothing_yet = not (state["options"] or state["cart"]["items"] or state["notes"] or state["limit"])
    return nothing_yet and not just_asked and listen.is_vague(state["text"])


def _from_the_label(state: State) -> str | None:
    """The answer to "does this have nuts?". The model only listens for an allergy in it."""
    asked = listen.asks_about_a_label(state["text"], state["options"] or state["cart"]["items"])
    return words.on_the_label(*asked, state["reply_in"]) if asked else None


def tools_for(state: State) -> list[dict]:
    if state["rounds"] >= MAX_ROUNDS or must_ask(state) or _from_the_label(state):
        return JUST_TALK
    if not state["rounds"] and listen.has_a_clear_wish(state["text"]):
        return NO_TALK  # the other half of "ask or act": with this much to go on, it has to act
    # In a live test the model chose group_order for "get me a biryani". It cannot choose what it cannot see.
    return TOOLS if state["group"] or listen.is_about_a_group(state["text"]) else NO_GROUP


async def decide(state: State, runtime: Run) -> dict:
    """The model picks an action. Talking is one of them, so code can check its words before showing them."""
    ctx, emit = runtime.context, runtime.stream_writer
    # A bill or an offer counts only for the very next message.
    expired = {"bill": None, "offer": None, "rounds": state["rounds"] + 1}
    said, calls = "", []
    try:
        async for part in llm.stream(
            prompt.to_decide(state, ctx.user, ctx.usual), tools_for(state), must_call=True
        ):
            if isinstance(part, str):
                said += part
            else:
                calls = part.tool_calls
                ctx.count(part)
    except llm.LLMError:
        return expired | {"no_model": True} | await _without_model(state, ctx.box, emit)
    talks = not calls or all(c["function"]["name"] == "talk" for c in calls)
    if talks and tools_for(state) is NO_TALK:  # some models talk even when they are not offered it
        return expired | await _without_model(state, ctx.box, emit)
    return expired | {"calls": calls or [_call("talk", {"text": said})]}


async def _without_model(state: State, box: ToolBox, emit) -> dict:
    """No model can answer. Search still understands plain food words and moods, so offer what it finds."""
    if _from_the_label(state):
        return {"calls": [_call("talk", {"text": "The label says it."})]}  # `act` reads the label
    wish, what = query.parse(state["text"]), listen.food_words(state["text"])
    if not state["rounds"]:
        mood = wish != query.ParsedQuery(words=wish.words) or listen.is_vague(state["text"])
        found = (await box.quiet("search_restaurants", query=what, limit=1))["match"] if what else "none"
        if found != "none" or (mood and not what):
            return {"calls": [_call("show_dishes", {"what": what})]}
    said = words.simple_only(state["reply_in"])
    emit(("text", {"delta": said}))
    return {"calls": [], "reply": said}


def after_decide(state: State) -> str:
    return "act" if state["calls"] else "finish"


def _allergies_the_model_heard(state: State) -> set[str]:
    """The model reports an allergy in a field of its own, however the user put it. A food no menu
    has a label for counts only if the user called it an allergy."""
    heard = []
    for call in state["calls"]:
        with suppress(KeyError, TypeError, ValueError, ValidationError):
            heard += Action(**json.loads(call["function"]["arguments"] or "{}")).allergies
    known = set(guardrails.normalise_allergens(heard))
    return known if listen.says_allergic(state["text"]) else known & guardrails.KNOWN_ALLERGENS


async def _protect(s: State, runtime: Run, heard: set[str], answer: str | None) -> None:
    """Make a rule of an allergy only the model understood, before its choice of food is carried out."""
    update = await _keep_rules(s, runtime, heard)
    s |= update
    if s["reply"]:
        s["calls"] = []
    elif update and not answer and all(c["function"]["name"] == "talk" for c in s["calls"]):
        # Its answer was written before the rule, so it may be about food that is out now.
        if s["cart"]["items"]:
            s["calls"] = [_call("show_bill", {})]
        else:
            _say(s, runtime, words.noted(["next"], s["reply_in"]))


def _say(s: State, runtime: Run, text: str) -> None:
    """Instead of whatever was decided."""
    s["calls"], s["reply"] = [], text
    runtime.stream_writer(("text", {"delta": text}))


async def act(state: State, runtime: Run) -> dict:
    """Carry out what was decided. The rules live in hands.py and on the server, not in the prompt."""
    s = State(**state) | {"bill": None, "offer": None}
    answer = _from_the_label(s)  # read before an unsafe dish leaves the screen
    if heard := _allergies_the_model_heard(s):
        await _protect(s, runtime, heard, answer)
    if answer:
        _say(s, runtime, answer)
    hands = Hands(s, runtime.context.box, runtime.stream_writer)
    results = []
    if len(s["calls"]) > 1:  # doing comes first; what happened is put into words afterwards
        s["calls"] = [c for c in s["calls"] if c["function"]["name"] != "talk"] or s["calls"][:1]
    for call in s["calls"]:
        name, raw = call["function"]["name"], call["function"]["arguments"]
        try:
            action = ACTIONS[name](**json.loads(raw or "{}"))
        except (KeyError, TypeError, ValueError, ValidationError) as error:
            call["function"]["arguments"] = "{}"  # broken JSON would break the next request
            told = f"INVALID: {type(error).__name__}. Check the tool name and arguments."
            results.append((call, told))
            continue
        read = await hands.do(name, action)
        if read is not None:
            results.append((call, read))
    if results and not (s["outcome"] or s["group_shown"]):
        answered = [c for c, _ in results]
        s["exchange"] = [
            *s["exchange"],
            {"role": "assistant", "content": "", "tool_calls": answered},
            *({"role": "tool", "tool_call_id": c["id"], "content": text} for c, text in results),
        ]
    s["calls"] = []
    done = s["outcome"] or s["reply"] or s["cart_changed"] or s["group_shown"] or s["bill_for_group"]
    if not done and s["rounds"] > MAX_ROUNDS:
        s["reply"] = words.sorry(s["reply_in"])
        runtime.stream_writer(("text", {"delta": s["reply"]}))
    return s


def after_act(state: State) -> str:
    if state["bill_for_group"] or (state["cart_changed"] and state["cart"]["items"]):
        return "bill"
    if state["outcome"] or state["group_shown"]:
        return "speak"
    return "finish" if state["reply"] else "decide"


async def accept(state: State, runtime: Run) -> dict:
    """The user said yes to a new cart or to a higher limit."""
    s = State(**state)
    try:
        await Hands(s, runtime.context.box, runtime.stream_writer).accept_offer()
    except ToolError as error:
        s["outcome"] = [{"did": "problem", "why": str(error)}]
    return s


async def bill(state: State, runtime: Run) -> dict:
    """Every change to the cart ends with a fresh bill, whatever the model said or forgot."""
    s, box, emit = State(**state), runtime.context.box, runtime.stream_writer
    limit = s["limit"]
    try:
        if s["bill_for_group"]:
            shown = await box.call(emit, "Preparing the group bill", "preview_group_order")
        else:
            await Hands(s, box, emit).drop_unsafe()
            if not s["cart"]["items"]:
                return s | {"bill": None}
            stated = limit if s["limit_said_now"] else None
            shown = await box.call(emit, "Preparing your bill", "preview_order", max_total=stated)
    except ToolError as error:
        s["outcome"].append({"did": "problem", "why": str(error)})
        return s | {"bill": None}
    preview = {k: shown[k] for k in ("cart", "delivery_address", "eta_minutes", "warnings")}
    if limit is not None and shown["cart"]["total"] > limit:
        over = f"The total of ₹{shown['cart']['total']} is over the ₹{limit} you mentioned earlier."
        preview["warnings"] = [*preview["warnings"], over]
    preview["second_ask"] = False
    emit(("preview", preview))
    if s["bill_for_group"]:
        emit(("cart", s["cart"]))  # the website takes a bill for the cart, so show the real cart again
    # The confirmation id stays in the state. The model never sees it.
    waiting = {"id": shown["confirmation_id"], "preview": preview, "for_group": s["bill_for_group"]}
    return s | {"bill": waiting}


async def order(state: State, runtime: Run) -> dict:
    """The user said yes to the bill on screen. Only this node can place an order."""
    box, emit = runtime.context.box, runtime.stream_writer
    waiting = state["bill"]
    try:
        result = await box.call(emit, "Placing your order", "place_order", confirmation_id=waiting["id"])
    except ToolError as error:
        # Usually the cart changed on another screen. Show a new bill instead of a dead end.
        why = {"did": "not_ordered", "why": error.for_people}
        for_group = waiting.get("for_group", False)
        changed = bool(state["cart"]["items"]) and not for_group
        return {"bill": None, "outcome": [why], "cart_changed": changed, "bill_for_group": for_group}
    if result["result"] == "second_confirmation_required":
        preview = waiting["preview"] | {"second_ask": True}
        emit(("preview", preview))
        return {"bill": waiting | {"id": result["confirmation_id"], "preview": preview}}
    cart = await box.quiet("view_cart")
    emit(("order", result["order"]))
    emit(("cart", cart))
    done = memory.fresh()
    cleared = {
        k: done[k] for k in ("options", "shown", "search", "quantity", "limit", "before", "offer", "diet")
    }
    if waiting.get("for_group"):
        cleared["group"] = done["group"]
    return cleared | {"order": result["order"], "bill": None, "cart": cart, "chosen_by_genie": {}}


def after_order(state: State) -> str:
    return "bill" if state["cart_changed"] or state["bill_for_group"] else "speak"


async def speak(state: State, runtime: Run) -> dict:
    """Put what happened into words."""
    ctx = runtime.context
    avoid = sorted({*ctx.user.allergens, *state["avoid"]})
    said = _fixed_words(state, state["diet"] or ctx.user.diet, avoid)
    if said is None:
        said = await _model_words(state, ctx, avoid)
    runtime.stream_writer(("text", {"delta": said}))
    return {"reply": said}


def _fixed_words(state: State, diet: str, avoid: list[str]) -> str | None:
    """What must be instant and can never be wrong is not left to a model."""
    outcome, reply_in = state["outcome"], state["reply_in"]
    if state["order"]:
        return words.placed(state["order"], reply_in)
    if state["checked_order"]:
        return words.STATUS[reply_in][outcome[-1]["status"]]
    if state["group_shown"] and not outcome:
        return words.group(state["group_shown"], reply_in)  # a model could misspell the link
    if len(outcome) == 1 and outcome[0]["did"] == "emptied_the_cart":
        return words.plain(state, avoid)
    if len(outcome) == 1 and outcome[0]["did"] == "compared_restaurants":
        return words.best_restaurants(outcome[0], reply_in)
    if len(outcome) == 1 and outcome[0].get("conflict"):  # why a dish was left out for their safety
        return words.left_out(outcome[0].get("asked_for", ""), diet, avoid, reply_in)
    if len(outcome) == 1 and outcome[0].get("honest_note"):  # a model sometimes left out the allergy
        return words.plain(state, avoid)
    nothing_new = all(done["did"] == "changed" or done.get("kind") == "not_in_cart" for done in outcome)
    if (
        state["noted"] and nothing_new and not state["cart"]["items"]
    ):  # it tried to change a dish that just left
        return words.noted(["next"], reply_in)
    if (
        state["bill"] and reply_in == listen.HINDI
    ):  # small models said "it is ordered" in Hindi, before it was
        return words.plain(state, avoid)
    if state["no_model"] or state["offer"]:  # do not wait a second time; and an offer needs a clear question
        return words.plain(state, avoid)
    return None


async def _model_words(state: State, ctx: Context, avoid: list[str]) -> str:
    """The model words it. If it fails, is slow or says something untrue, plain sentences do the job."""
    said, finished = "", False
    asked = prompt.to_speak(state, state["diet"] or ctx.user.diet)
    with suppress(llm.LLMError), move_on_after(WORDS_MAY_TAKE):
        async for part in llm.stream(asked, [], temperature=0.4, longest_queue=WORDS_MAY_WAIT):
            if isinstance(part, str):
                said += part
            else:
                ctx.count(part)
                finished = True
    # Checked as a whole before anybody sees it. It is one or two sentences, so waiting costs very little.
    if not finished or not _can_say(said, state, asked[-1]["content"]):
        said = words.plain(state, avoid)
    else:
        said = _with_the_right_question(said, state)
    said = re.sub(r"\bcard(s?)\b", lambda m: "dishes" if m[1] else "dish", said)  # our word, not theirs
    return said.replace("कार्ड", "डिश")


def _with_the_right_question(said: str, state: State) -> str:
    """A yes to a bill places the order, so a bill is followed by that question and no other."""
    if state["bill"]:
        said = claims.only_questions(said, about_the_order=True)
        return said if claims.asks_to_confirm(said) else f"{said} {words.ASK[state['reply_in']]}".strip()
    if state["new_cards"]:
        said = claims.only_questions(said, about_the_order=False)
        return said if said.endswith("?") else f"{said} {words.WHICH[state['reply_in']]}".strip()
    return said


def _text_of(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def _can_say(said: str, state: State, facts: str) -> bool:
    """In the user's language, and nothing in it goes against the facts."""
    if not said.strip():
        return False
    hindi = listen.in_hindi_script(said)
    if hindi != (state["reply_in"] == listen.HINDI):
        return False
    if state["reply_in"] == listen.HINGLISH and listen.language(said, listen.HINGLISH) != listen.HINGLISH:
        return False
    bill = state["bill"] and state["bill"]["preview"]["cart"]["items"]
    if (not bill and claims.mentions_a_bill(said)) or claims.calls_it_safe(said, bill or state["options"]):
        return False
    names = [d["name"] for d in bill or state["options"]]
    if query.allergens_named(said) - query.allergens_named(_text_of([state["outcome"], names])):
        return False  # what a dish holds is said by its label and by code, never from a model's memory
    if claims.claims_order_placed(said) or (claims.claims_action(said) and not state["cart_changed"]):
        return False
    missing = [d for done in state["outcome"] if done["did"] == "missing" for d in done["dishes"]]
    if any(not query.tokens(d) & query.tokens(said) for d in missing):
        return False  # it does not mention what could not be found
    gone = [d for done in state["outcome"] if done["did"] == "added" for d in done.get("took_out", [])]
    if any(base_name(d).lower() in said.lower() for d in gone) and not listen.wants_to_replace(said):
        return False  # it names a dish that is no longer in the cart, without saying so
    levels = {d["spice_level"] for d in (bill or state["options"])}
    hotter = any(done["did"] == "swapped" for done in state["outcome"])
    facts += f" {len(state['options'])}"  # "I found 3 for you"
    return not claims.is_untrue(said, facts, levels, hotter=hotter, bill=bool(bill))


async def finish(state: State, runtime: Run) -> dict:
    """Correct false claims, offer quick replies and remember the turn."""
    ctx, emit = runtime.context, runtime.stream_writer
    reply = f"{state['noted']}\n\n{state['reply']}".strip()
    if claims.claims_order_placed(reply) and not (state["order"] or state["checked_order"]):
        correction = f"\n\n{words.NOT_YET[state['reply_in']]}"
        reply += correction
        emit(("text", {"delta": correction}))
    said = {"role": "assistant", "text": reply}
    if state["new_cards"]:
        said["options"] = state["options"]
    if state["order"]:
        said["order"] = state["order"]
    replies = chips.suggest(state, ctx.usual)
    emit(("suggestions", {"chips": replies}))
    emit(("memory", {"limit": state["limit"], "avoid": state["avoid"], "notes": state["notes"]}))
    messages = [*state["messages"], {"role": "user", "text": state["text"]}, said]
    return {"messages": messages, "reply": reply, "suggestions": replies}


def _build():
    graph = StateGraph(State, context_schema=Context)
    for node in (hear, decide, act, accept, bill, order, speak, finish):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "hear")
    graph.add_conditional_edges("hear", after_hear, ["order", "accept", "act", "decide", "finish"])
    graph.add_conditional_edges("decide", after_decide, ["act", "finish"])
    graph.add_conditional_edges("act", after_act, ["bill", "speak", "decide", "finish"])
    graph.add_conditional_edges("accept", after_act, ["bill", "speak", "decide", "finish"])
    graph.add_conditional_edges("order", after_order, ["bill", "speak"])
    graph.add_edge("bill", "speak")
    graph.add_edge("speak", "finish")
    graph.add_edge("finish", END)
    return graph.compile()


GRAPH = _build()


async def run_turn(user: User, text: str, tapped: str | None = None) -> AsyncIterator[Event]:
    """Answer one message. The web app understands these events: tool_start, tool_end, text, cart, options,
    preview, order, suggestions, memory, profile, error and done."""
    started = time.monotonic()
    state = State(
        **await to_thread.run_sync(memory.load, user.id), text=text, tapped=tapped, rounds=0, outcome=[],
        exchange=[], reply="", order=None, cart_changed=False, new_cards=False, checked_order=False,
        group_shown=None, bill_for_group=False, no_model=False, noted="", declined=False, turned_down=None,
    )  # fmt: skip
    usual = await to_thread.run_sync(memory.usual_orders, user)
    async with open_toolbox(user) as box:
        ctx = Context(user, box, usual)
        try:
            async for mode, part in GRAPH.astream(state, context=ctx, stream_mode=["custom", "values"]):
                if mode == "custom":
                    yield part
                else:
                    state = part
        finally:
            # Also after a crash: an order that was placed must be remembered.
            await to_thread.run_sync(memory.save, user.id, state)
    seconds = round(time.monotonic() - started, 2)
    yield "done", ctx.stats | {"tool_calls": box.calls, "seconds": seconds}


async def summarise(user_id: str) -> None:
    """Fold older messages into the summary. Runs after the reply, so nobody waits for it."""
    saved = await to_thread.run_sync(memory.load, user_id)
    waiting = saved["messages"][saved["summarised"] :]
    if len(waiting) <= memory.SUMMARISE_AFTER:
        return
    old = waiting[: -memory.RECENT]
    summary = ""
    async for part in llm.stream(prompt.to_summarise(saved["summary"], old), []):
        summary += part if isinstance(part, str) else ""
    if summary.strip():
        await to_thread.run_sync(memory.add_summary, user_id, summary.strip()[:900], old)
