"""Short explanations of specifications, written for Specora.

They explain what a field means. They never describe a particular phone, and an answer never uses
them as evidence for a product's specifications.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Guide:
    key: str
    title: str
    terms: tuple[str, ...]
    text: str
    basis: str


GUIDES = (
    Guide(
        "battery-capacity",
        "Battery capacity and battery life",
        ("battery capacity", "battery life", "mah"),
        "Battery capacity in mAh is how much charge a battery holds. It is not running time. "
        "Running time also depends on the screen, the processor, the software and how the phone "
        "is used, so a larger number does not guarantee longer use.",
        "General definition of milliampere-hours",
    ),
    Guide(
        "camera-megapixels",
        "Camera megapixels",
        ("megapixel", "megapixels", "mp"),
        "Megapixels count the dots in a photo. They set how large a photo can be, not how good it "
        "looks. Sensor size, lens and image processing also matter, so megapixels alone cannot "
        "rank cameras by quality.",
        "General definition of megapixels",
    ),
    Guide(
        "ip-rating",
        "IP water and dust ratings",
        (
            "ip rating",
            "ip ratings",
            "water resistance",
            "water resistant",
            "ip68",
            "ip67",
            "ip54",
            "ip52",
            "ipx8",
            "waterproof",
        ),
        "An IP rating has two digits. The first, from 0 to 6, is protection against dust and solid "
        "objects. The second, from 0 to 9, is protection against water. An X means that part was "
        "not rated, so IPX8 states a water rating but no dust rating. A rating is not a promise "
        "that a phone is waterproof.",
        "IEC 60529 ingress protection code",
    ),
    Guide(
        "nfc",
        "NFC",
        ("nfc", "near field communication", "contactless", "tap to pay"),
        "NFC is a very short range radio link. Phones use it for contactless payment, transit "
        "cards and quick pairing. Whether a payment service works also depends on the app, the "
        "bank and the country.",
        "General definition of near-field communication",
    ),
    Guide(
        "5g",
        "5G",
        ("5g",),
        "5G is the mobile network generation after 4G. A 5G phone needs coverage and a suitable "
        "plan from the network operator to use it. Supported bands vary and are not listed in "
        "this catalogue.",
        "General definition of fifth-generation mobile networks",
    ),
    Guide(
        "refresh-rate",
        "Display refresh rate",
        ("refresh rate", "hz", "hertz"),
        "Refresh rate in Hz is how many times a second the screen can redraw. A higher rate can "
        "make scrolling look smoother and can use more power. It does not describe brightness, "
        "colour or sharpness.",
        "General definition of display refresh rate",
    ),
    Guide(
        "ram-storage",
        "RAM and storage",
        ("ram", "storage"),
        "RAM is working memory for the apps that are open now. Storage keeps apps, photos and "
        "files when the phone is off. They are both measured in GB but one cannot replace the "
        "other.",
        "General definitions of memory and storage",
    ),
    Guide(
        "processor-tier",
        "Processor tier",
        ("processor tier", "processor tiers"),
        "Processor tier is the catalogue's own broad grouping of phones by processor class. It is "
        "not a benchmark result, and two phones in the same tier can perform differently.",
        "Specora catalogue column",
    ),
)
