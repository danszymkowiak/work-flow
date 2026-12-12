"""Stock levels and reorder decisions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    """One product line in the shop."""

    sku: str
    on_hand: int
    reorder_at: int


def needs_reorder(item: Item) -> bool:
    """Return True when the item is at or below its reorder level."""
    return item.on_hand <= item.reorder_at


def receive(item: Item, quantity: int) -> Item:
    """Return the item after a delivery of ``quantity`` units."""
    if quantity <= 0:
        raise ValueError(f"delivery quantity must be positive, got {quantity}")
    return Item(item.sku, item.on_hand + quantity, item.reorder_at)
