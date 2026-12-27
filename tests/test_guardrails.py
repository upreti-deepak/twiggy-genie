import pytest
from app import store

def test_allergen_is_blocked():
    token = store.new_user("nonveg", ["dairy"], "Pune")
    dish = next(d for d in store.D.values() if "dairy" in d["allergens"])
    assert "dairy" in store.blocked(store.load(token), dish)

def test_order_needs_valid_confirmation():
    token = store.new_user(city="Pune")
    with pytest.raises(ValueError):
        store.place(token, "made-up")
