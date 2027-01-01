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
    Guide(
        "noise-cancelling",
        "Noise cancelling",
        ("anc", "noise cancelling", "noise canceling", "noise cancellation"),
        "Active noise cancelling, or ANC, uses microphones to play sound that cancels steady noise "
        "such as an engine. It is different from noise isolation, which only blocks sound by "
        "sealing the ear.",
        "General definition of active noise control",
    ),
    Guide(
        "lumens",
        "Lumens and watts",
        ("lumens", "lumen", "watts for bulbs", "brightness"),
        "Lumens measure how much light a bulb gives. Watts measure how much power it uses. An LED "
        "gives the same light as an older bulb for far fewer watts, so compare bulbs by lumens.",
        "General definitions of luminous flux and power",
    ),
    Guide(
        "colour-temperature",
        "Colour temperature",
        ("colour temperature", "color temperature", "kelvin", "warm white", "cool white"),
        "Colour temperature, in kelvin, is how warm or cool white light looks. Around 2700 K is "
        "warm and yellowish, and around 5000 K and above is cool and bluish. It does not say how "
        "bright the light is.",
        "General definition of correlated colour temperature",
    ),
    Guide(
        "thread-count",
        "Thread count",
        ("thread count", "thread counts", "tc"),
        "Thread count is the number of threads in a square inch of fabric. Makers count layered "
        "threads in different ways, so a higher number does not guarantee softer or stronger "
        "sheets.",
        "General definition of thread count",
    ),
    Guide(
        "bluetooth-version",
        "Bluetooth versions",
        ("bluetooth version", "bluetooth versions", "bluetooth 5"),
        "The Bluetooth version is the standard a device follows. Newer versions can use less power "
        "and reach further, but both devices must support a feature for it to work, and the "
        "version does not describe sound quality.",
        "Bluetooth Core Specification, general description",
    ),
    Guide(
        "vesa",
        "VESA sizes for TV mounts",
        ("vesa",),
        "VESA is the spacing of the screw holes on the back of a TV, in millimetres. A 400 x 400 "
        "mount fits holes 400 mm apart each way. Check it together with the TV's weight.",
        "General description of the VESA mounting interface",
    ),
)
