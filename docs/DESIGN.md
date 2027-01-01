# Design

Specora should feel like a small, careful technology shop: the phone first, few words, nothing shouting. This page is the reference for anyone changing the interface.

## Tokens

All of them live in `frontend/app/globals.css`. Components use the names, never raw colours. Tailwind's own palette is switched off, so a stray `bg-purple-500` produces nothing.

| Name | Value | Use |
|---|---|---|
| `porcelain` | `#F6F4EF` | The page |
| `paper` | `#EEECE5` | Image stages and the notice strip |
| `ink` | `#242522` | Text and primary buttons |
| `charcoal` | `#565750` | Secondary text |
| `grey` | `#898A82` | Control borders and icons. Too light for small text |
| `hairline` | `#E3E0D8` | Dividers |
| `forest` | `#34483F` | Selected, active and hover states only |
| `moss` | `#E8E9E1` | Selected surfaces, and an image stage on hover |
| `olive` | `#858675` | Reserved for small marks. Not used for text |
| `studio` | `#171916` | The one dark section, on the home page |
| `alert` | `#8C3A26` | Problems. The only addition to the brief's palette |

Corners are 2 px. Dividers are hairlines, and cards have no boxes. Sections are separated by one measure (`.section`), inside one container (`.page`, 1440 px at most).

## The signature: corner marks

Four fine corner marks frame a phone and close in when it fits. They stand for what the shop does, which is narrowing a catalogue down to the right phone. There is one motif, and it means one thing.

| Where | What it says |
|---|---|
| Home page scenes, product gallery, comparison | This is the phone being looked at |
| A card, on hover | The marks appear |
| A card being compared, and the first answer to a search ("Closest fit") | The marks close in and turn forest green |
| The Compare button and Shoppie's name | The marks in miniature. The centre fills when the phone is chosen |

It is the `.fit` class in `globals.css` and `FitIcon`. Use it around pictures of phones only, never as decoration for text, panels or buttons.

## Type

| Family | Where | Files |
|---|---|---|
| Newsreader, display cut | Page and section headings, product names on their own page, a few italic phrases | 21 KB and 23 KB |
| Manrope, variable | Everything else, including prices and every number | 24 KB, and 1 KB for ₹ |

`.display`, `.title` and `.label` are the only heading styles. Numbers use tabular figures so columns line up. `frontend/assets/source/build_fonts.py` rebuilds the files. Both families use the SIL Open Font License, kept beside them.

## Pictures

The catalogue has no photographs, and the demonstration phones don't exist. So the site uses original renders of six unbranded phones, each in three finishes and four views (back, front, side and camera detail), all with the same lens, light and stage. That is 72 pictures. Each view is a separate render, not a crop or a relabelled copy.

- A picture is never presented as the listed phone. Its text alternative says it is an illustration, and a line beside the pictures says so too.
- The body follows the model line, so a "Pro" looks like the other "Pro" phones and a "Trail" looks rugged. A name without a known line gets one of the six by its text. The finish steps with the brand and the 4G or 5G version. Neither is a claim about the phone or a colour option.
- The files are in `frontend/public/devices`. The browser asks for the size it needs, in WebP, and only loads pictures near the screen.
- If a picture will not load, its stage keeps its size and says so. There is no broken-image icon and nothing moves.
- When a product has an `image_url`, that picture is shown instead, on the same stage.

`frontend/assets/source/render_devices.py` is the whole scene. Render with Blender, then run `pack_images.py`.

## Motion

Short, eased and never needed to understand the page. There is no animation library.

- Sections rise a little as they scroll into view. Text only moves and never fades, so it is always readable.
- On hover, a phone shifts 6 px, its stage changes tone and the corner marks appear.
- Panels slide from their edge. Adding to the cart changes the button to "Added" and the count ticks over.
- `prefers-reduced-motion` switches all of it off.

## Rules worth keeping

- The strip "Demonstration catalogue · No purchases available" is on every page.
- Nothing floats over products except the comparison tray, and only after something is chosen.
- "Not listed" is set in italics so it can't be read as "No". In a comparison, a row that no phone lists is named once under the table.
- The comparison marks only plain measures: lowest price, lightest, most storage, largest battery. RAM, megapixels and refresh rate are shown without a winner, because more of them proves little.
- On wide screens the page makes room for Shoppie, so the results it changes stay visible.
- No invented discounts, ratings, popularity or delivery promises.
