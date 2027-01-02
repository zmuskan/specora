"""Where catalogue records come from, and the credit each source requires."""

from __future__ import annotations

from dataclasses import dataclass

DEMO_SOURCE = "demonstration"  # made-up phones, for automated tests only
ABO_SOURCE = "amazon-berkeley-objects"


@dataclass(frozen=True)
class DataSource:
    key: str
    name: str
    licence: str | None = None
    licence_url: str | None = None
    url: str | None = None
    credit: str | None = None
    changes: str | None = None  # CC BY asks for changes to be indicated
    note: str | None = None
    # A reference catalogue has no offers, so its products can be saved to a cart without a price.
    reference_only: bool = False


SOURCES = {
    ABO_SOURCE: DataSource(
        ABO_SOURCE,
        "Amazon Berkeley Objects",
        "CC BY 4.0",
        "https://creativecommons.org/licenses/by/4.0/",
        "https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/index.html",
        "Product data, images and 3D models: Amazon.com. Dataset built by Matthieu Guillaumin, "
        "Thomas Dideriksen, Kenan Deng, Himanshu Arora (Amazon.com), Jasmine Collins and "
        "Jitendra Malik (UC Berkeley).",
        "Specora selected English listings, grouped repeats, converted units, and read "
        "specifications out of the listing text. Images are resized.",
        "A historical research catalogue from 2021. It has no prices or stock, and it is not a "
        "current offer.",
        reference_only=True,
    ),
    DEMO_SOURCE: DataSource(
        DEMO_SOURCE, "Sample phones", note="Made-up phones used to test the shop."
    ),
}


def source(key: str) -> DataSource:
    return SOURCES.get(key) or DataSource(key, key)
