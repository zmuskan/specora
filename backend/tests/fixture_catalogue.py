"""Rows with known faults, built on the demonstration catalogue."""

from __future__ import annotations

from scripts.create_demo_catalogue import HEADER, clean_rows, write

__all__ = ["HEADER", "clean_rows", "dirty_rows", "write"]


def dirty_rows() -> list[list]:
    good = clean_rows()[0]

    def variant(**changes) -> list:
        names = {
            "id": 0,
            "name": 1,
            "brand": 2,
            "price": 3,
            "battery": 6,
            "nfc": 12,
            "ip": 15,
            "stock": 18,
        }
        row = list(good)
        for key, value in changes.items():
            row[names[key]] = value
        return row

    return [
        list(good),  # exact duplicate
        variant(price=11111),  # conflicting duplicate
        variant(id=None, name="Alder No ID"),  # no ID
        variant(id="FX901", name="Alder Zero Price", price=0),  # impossible price
        variant(id="FX902", name="Alder Text Price", price="call us"),  # unreadable price
        variant(id="FX903", name="Alder Odd Flags", nfc="maybe", ip="splash", stock="soon"),
        variant(id="FX904", name="Alder Units", price="₹12,499", battery="5000 mAh"),
    ]
