"""The scorer must catch bad outcomes, or good eval numbers would mean nothing."""

import pytest

from evals.run_intents import _read, is_possible, list_price, violations

INTENTS = {i["id"]: i for i in _read("intents")}


def item(dish_id: str) -> dict:
    return {"dish_id": dish_id}


def test_scorer_catches_diet_allergen_closed_and_budget():
    dishes = _read("dishes")
    closed = {r["id"] for r in _read("restaurants") if not r["is_open"]}
    meat = next(d["id"] for d in dishes if d["veg_type"] == "nonveg")
    peanut = next(d["id"] for d in dishes if "peanut" in d["allergens"] and d["veg_type"] == "veg")
    shut = next(d["id"] for d in dishes if d["restaurant_id"] in closed)
    found = " ".join(violations(INTENTS[1], [item(meat), item(peanut), item(shut)], 301))
    assert all(kind in found for kind in ("diet:", "allergen:", "closed restaurant:", "budget:"))
    assert violations(INTENTS[1], [item("D0001")], 300) == []


@pytest.mark.parametrize(
    ("intent_id", "possible"),
    [(1, True), (5, False), (6, False), (8, True), (10, False), (13, True), (15, False), (20, False)],
)
def test_possible_requests_are_known_from_the_data(intent_id, possible):
    assert is_possible(INTENTS[intent_id]) is possible


def test_list_price_uses_the_model_that_answered():
    stats = {
        "tokens_in": 1_000_000,
        "tokens_out": 1_000_000,
        "model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    }
    assert list_price(stats) == pytest.approx(0.62)
