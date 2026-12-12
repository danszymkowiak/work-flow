import pytest

from inventory.stock import Item, needs_reorder, receive


def test_item_at_reorder_level_needs_reorder() -> None:
    assert needs_reorder(Item("A1", on_hand=5, reorder_at=5))


def test_item_above_reorder_level_does_not() -> None:
    assert not needs_reorder(Item("A1", on_hand=6, reorder_at=5))


def test_receive_adds_stock() -> None:
    assert receive(Item("A1", 2, 5), 10) == Item("A1", 12, 5)


def test_receive_rejects_non_positive_quantity() -> None:
    with pytest.raises(ValueError, match="positive"):
        receive(Item("A1", 2, 5), 0)
