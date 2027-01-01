# Dataset card

Four sources, kept apart.

## 1. Amazon Berkeley Objects (the shop's product facts)

| | |
|---|---|
| Source | https://registry.opendata.aws/amazon-berkeley-objects/ |
| Licence | CC BY 4.0 for data, images and 3D models. Credit in [NOTICE.md](../NOTICE.md) and in every page's footer |
| Used | 24,187 of 147,702 records, in 27 categories |
| Nature | A historical research catalogue. No prices, stock, ratings or reviews exist in it |
| Language | English listings only |
| Excluded | Clothing, shoes, jewellery, food, health, consumables, repeats, and records without an English title or picture |

Counts, exclusions, coverage by category and known faults are in [CATALOGUE_AUDIT.md](CATALOGUE_AUDIT.md).

What is stored:

- The **original record** (`product_source_records`), unchanged, with the identifiers of any listings grouped into it and the import time.
- The **normalised product** (`products`): identifier, title, brand, category, kind, description, picture links, source and source link.
- **Specifications** (`attributes`), each with the words or field it was read from (`attribute_sources`). Anything not stated is unknown.

The dataset is not copied into this repository, except for `data/abo-sample`: 1,016 original records for the tests.

## 2. Amazon Shopping Queries Dataset, ESCI (search evaluation only)

| | |
|---|---|
| Source | https://github.com/amazon-science/esci-data |
| License | Apache-2.0 |
| Version | Commit `7916cdf6ab75a462e77f20ab40428a10923998d5`. File hashes are in `docs/evaluation/retrieval.json` |
| Fields used | Query, label, split, title, description, bullet points, brand, colour, locale |
| Locale | US English only. Japanese and Spanish records are excluded |
| Use | Measuring search and choosing two weights. Never loaded into the shop |

| Measured | Count |
|---|---|
| Judgements, all locales | 2,621,288 (US 1,818,825, Japan 446,053, Spain 356,410) |
| US queries | 97,345 |
| Queries naming a phone | 412 |
| Removed because their Exact products are not handsets | 160 |
| Queries kept | 252 (197 train, 55 test) |
| Judgements kept | 4,708 (Exact 2,256, Substitute 1,663, Complement 575, Irrelevant 214) |
| Products searched | 4,574, of which 2,428 were judged for a kept query |
| No description, no bullet points | 2,061, 392 |

The split is ESCI's own, and no query is in both parts. Products from removed queries stay as distractors.

Limitations: these are US queries about real brands, not Indian shoppers or this catalogue. Phone queries are chosen by patterns, so a few are wrong or missed. Unjudged products count as irrelevant. There are no structured prices or specifications.

## 3. Made-up phones (tests only)

60 made-up phones, created by `python -m scripts.create_demo_catalogue`. They are not real products, and `import_abo` removes them from the shop.

- Brands are tree names (Alder, Birch, Cedar, Maple, Rowan) and IDs start with `FX`.
- Values are drawn with a fixed seed from ranges that suit each line, so a "Max" has more memory than a "Lite". Some NFC and water-resistance values are left out on purpose.
- Imported with `--source demonstration`. The site then labels them as made-up samples.
- Results measured on it describe the software, not real phones or real recommendation accuracy.

## 4. Smartphone workbook (the original prototype's data)

| | |
|---|---|
| Source | `data/catalogue.xlsx`, held by the repository owner |
| Access | Assignment-provided, and described in the original README as not for public distribution. Never committed |
| Nature | Fictional phones and prices in rupees. Not real merchant stock |
| Status | **Never supplied, and no longer needed.** Row count, missing values and duplicates have not been measured. The prototype's "500 phones" is unverified |

Expected columns: Product ID, Product Name, Brand, Price (INR) and Stock Status are required. Storage, RAM, Battery, Main Camera, Weight, Display Refresh, Processor Tier, 5G, NFC, Wireless Charging, Dual SIM, Water Resistance, Warranty, Delivery, Key Features and Image URL are optional. Processor, Display Size and Operating System are also read if present. Unrecognised columns are kept as extra attributes.

Validation:

- Blank, unreadable or impossible values become "not listed" and are reported. Nothing is filled in or corrected.
- Yes/no fields have three states: yes, no, not listed.
- A row is rejected if it has no ID, name or brand, or repeats an ID. Repeats with different values are reported as conflicts.
- Image links must be HTTPS.
- Each import stores the file's SHA-256 and the full report.

`python -m scripts.inspect_catalogue` prints the measurements without writing anything.

## Not used

WANDS covers furniture search at Wayfair. Amazon Reviews 2023 has no licence that allows it. Other candidates are listed in the [audit](CATALOGUE_AUDIT.md#other-sources-considered).
