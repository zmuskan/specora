# Catalogue audit: Amazon Berkeley Objects

Measured on 2027-01-01 from every record in the official archive.

**In short:** 24,187 of the 147,702 records are usable in this shop, across 27 categories. All of them have a real picture. **None has a price or stock.** Furniture, home, lighting and kitchenware are strong. Electronics are thin, and there are no monitors.

## Source and licence

| | |
|---|---|
| Dataset | Amazon Berkeley Objects (ABO), listings archive, 87 MB |
| Source | https://registry.opendata.aws/amazon-berkeley-objects/, files from `amazon-berkeley-objects.s3.amazonaws.com` |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), covering data, images and 3D models. Commercial use and adaptation are allowed with credit and a note of changes |
| Credit | See [NOTICE.md](../NOTICE.md). The footer of every page shows it too |
| Nature | A historical research catalogue. Not live stock, not current offers |

The importer checks the archive against a stored SHA-256, so it only accepts the file measured here.

## What the archive holds

| Measure | Records |
|---|---|
| Records | 147,702 |
| Distinct product identifiers, all 10 characters | 145,615 (2,087 rows repeat one from another Amazon site) |
| Product types | 576 |
| With a title, in any language | 147,702 |
| With an English title | 122,681 |
| With a brand | 147,643 |
| With a store category path | 140,749 |
| With bullet points | 131,570 |
| With a long description | 4,240 (2,005 in English) |
| With a colour, weight, material, dimensions | 116,180, 106,194, 53,585, 43,338 |
| With a main picture that exists | 147,127 |
| With two or more pictures | 137,567 |
| With a 360-degree sequence, a 3D model | 8,222, 7,960 |
| **With a price, currency, stock, rating or review** | **0. The fields do not exist** |

## What was left out

Each record is counted once, under the first reason that applies.

| Reason | Records |
|---|---|
| Phone case designs repeated for other phone models, now one product each | 62,645 |
| Product type outside the shop: shoes, clothing, jewellery, food, health, cleaning supplies | 31,341 |
| No English title | 25,021 |
| Same title and colour as a kept product | 1,203 |
| Broad type, and the title does not say what it is | 894 |
| Same product listed on another Amazon site | 725 |
| Clothing or fashion found by its title or store path | 573 |
| No picture | 460 |
| Food, health or consumable found by its title | 441 |
| No brand, or no name once the brand is removed | 164 |
| Placeholder listing | 48 |
| **Kept** | **24,187** |

These add up to 147,702. Phone cases alone are 64,853 records, 44% of the archive.

## What was kept

| Category | Products | Two or more pictures | Kind known | Any specification | Description |
|---|---|---|---|---|---|
| Sofas and chairs | 3,674 | 3,528 | 3,674 | 3,661 | 3,355 |
| Bedding, bath and curtains | 2,963 | 2,546 | 2,916 | 2,892 | 2,236 |
| Phone cases and protectors | 2,224 | 1,956 | 2,206 | 2,223 | 2,215 |
| Decor | 1,941 | 1,926 | 1,831 | 1,932 | 1,712 |
| Storage and organisation | 1,712 | 1,615 | 1,560 | 1,661 | 1,521 |
| Lighting | 1,556 | 1,482 | 1,359 | 1,554 | 1,390 |
| Cookware and tableware | 1,155 | 1,085 | 907 | 1,146 | 952 |
| Tools and hardware | 1,150 | 1,073 | 801 | 1,112 | 940 |
| Tables and desks | 1,068 | 1,011 | 1,050 | 1,056 | 986 |
| Rugs and mats | 1,062 | 1,036 | 1,062 | 1,048 | 950 |
| Office and stationery | 975 | 833 | 512 | 958 | 770 |
| Cables, chargers and batteries | 659 | 585 | 641 | 637 | 528 |
| Beds and mattresses | 617 | 596 | 599 | 615 | 548 |
| Luggage and bags | 491 | 443 | 413 | 477 | 428 |
| Computer accessories | 472 | 423 | 412 | 448 | 392 |
| Sports and fitness | 441 | 419 | 337 | 429 | 375 |
| Pet supplies | 404 | 324 | 309 | 368 | 287 |
| Garden and outdoor | 323 | 267 | 182 | 307 | 280 |
| Car accessories | 300 | 260 | 32 | 296 | 201 |
| Home appliances | 245 | 237 | 240 | 235 | 206 |
| Kitchen appliances | 163 | 161 | 137 | 162 | 143 |
| Speakers and audio | 162 | 149 | 126 | 156 | 142 |
| TV mounts and accessories | 99 | 77 | 88 | 95 | 80 |
| Camera gear | 96 | 81 | 72 | 92 | 88 |
| Home security | 82 | 79 | 75 | 78 | 65 |
| Toys and baby | 79 | 62 | 68 | 74 | 68 |
| Headphones | 74 | 65 | 74 | 74 | 63 |
| **All** | **24,187** | **22,319** | **21,683** | **23,786** | **20,921** |

All 24,187 have at least one picture, matched to the product by the dataset's own image identifiers.

### Electronics in detail

74 headphones, 59 speakers, 15 microphones, 2 turntables, 11 coffee makers, 16 kettles, 5 air fryers, 1 camera. **Not in the catalogue at all:** monitors, and anything that lists noise cancelling, Wi-Fi or voice-assistant support as a specification we could read. Asked for one, the shop says so.

### How often specifications are listed

| Category | Most listed |
|---|---|
| Seating (3,674) | Weight 3,128, colour 2,714, width 2,627, height 2,543, depth 2,508, material 2,386 |
| Lighting (1,556) | Colour 1,231, material 896, height 823, bulb included 770, power 607, dimmable 369, brightness 368 |
| Bedding and bath (2,963) | Colour 1,988, material 1,939, bed size 877, thread count 520 |
| Cookware (1,155) | Material 944, colour 878, pieces 517, capacity 413, dishwasher safe 357 |
| Headphones (74) | Weight 60, fit 59, colour 58, wireless 50, microphone 31, Bluetooth 18, battery time 9 |
| Speakers (162) | Weight 113, colour 92, power 44, Bluetooth 44, battery time 19 |

Anything else is stored as unknown and shown as "Not listed". The full table is saved with each import.

## Quality of the values

- Specifications are read from the listing's own title, bullet points and fields. Each keeps the words it came from.
- The dataset's structured dimensions are unreliable. Where a title also gives a size, the field agreed on height 72% of the time and on width 56%. They are shown only as "Size on record" and are never filtered on.
- When a title names one colour and the colour field another, the colour is left unknown.
- Some source values are wrong, and nothing here can detect all of them. One Sony speaker lists a weight of 57 g.
- Categories for broad source types come from the title. Reading about 550 random products by eye found roughly one in 25 on the wrong shelf. The patterns found were corrected, and the check was not repeated on a fresh sample, so some misplaced products remain.

## Other sources considered

None was imported.

| Source | Finding |
|---|---|
| Octaprice product datasets | No licence could be confirmed, so excluded. The repository itself was not opened |
| Open Icecat | Limited to sponsoring brands, and image rights can be withdrawn |
| Klarna Product-Page Dataset | CC BY-SA 4.0 for the collection, but the page content belongs to the merchants |
| Amazon Reviews 2023 | Its authors say they "are not in a position to assign a license" and released it mainly for research. Excluded, as the brief asked |
| Scraping retailers | Not done |

Prices need a licensed feed, such as a retailer's affiliate programme. The import pipeline accepts more sources: each has an entry in `services/catalogue/sources.py` with its licence and credit, and its own reader.

## Reproduce

```bash
cd backend
uv run python -m scripts.import_abo ../data/abo --download --report-only   # counts, writes nothing
```
