# Design

Specora should feel like a small, careful shop: the product first, few words, nothing shouting. This page is the reference for anyone changing the interface.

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
| `studio` | `#171916` | The dark Shoppie section on the home page |
| `night` | `#0D0907` | Where the home page picture ends. Nowhere else |
| `alert` | `#8C3A26` | Problems. The only addition to the brief's palette |

Corners are 2 px. Dividers are hairlines, and cards have no boxes. Sections are separated by one measure (`.section`), inside one container (`.page`, 1440 px at most).

## The signature: corner marks

Four fine corner marks frame a product and close in when it fits. They stand for what the shop does, which is narrowing a catalogue down to the right one. There is one motif, and it means one thing.

| Where | What it says |
|---|---|
| Home page scenes below the hero, product gallery, comparison | This is the thing being looked at |
| A card, on hover | The marks appear |
| A card being compared, and the first answer to a search ("Closest fit") | The marks close in and turn forest green |
| The Compare button and Shoppie's name | The marks in miniature. The centre fills when the product is chosen |

It is the `.fit` class in `globals.css` and `FitIcon`. Use it around pictures of products only, never as decoration for text, panels or buttons.

## Type

| Family | Where | Files |
|---|---|---|
| Newsreader, display cut | Page and section headings, product names on their own page, a few italic phrases | 21 KB and 23 KB |
| Manrope, variable | Everything else, including prices and every number | 24 KB, and 1 KB for ₹ |

`.display`, `.title` and `.label` are the only heading styles. Numbers use tabular figures so columns line up. `frontend/assets/source/build_fonts.py` rebuilds the files. Both families use the SIL Open Font License, kept beside them.

## Pictures

Products show the **real photographs from their own record**, and nothing else.

- Pictures keep their shape and sit on one warm stage. A white background is blended into it, so the shelves look like one shop.
- If a picture will not load, its stage keeps its size and says so. A missing picture is never replaced with another product's.
- The browser asks for the size it needs and only loads pictures near the screen.
- Two home page scenes, a lit table lamp and three dining chairs, are original renders of 3D models from the same dataset. `render_scenes.py` is the scene. They are credited in [NOTICE.md](../NOTICE.md).

The made-up phones used in tests have no photographs. They use original renders of six unbranded phones in `frontend/public/devices`, always labelled as illustrations (`render_devices.py`).

## The opening picture

The home page opens on a dark studio that runs edge to edge, behind the navigation and without a frame. It is a deliberate contrast. Everything after it is porcelain again.

- **Layers.** The empty studio, then "The right fit." as real text, then the armchair. Each is measured in widths of the picture, so the chair covers the same part of the "t" and the "f" at every size.
- **Two compositions.** Wide screens get a 16:9 picture with the search on it. Phones get a 4:5 picture of their own, with the type on two lines and the search below it, so nothing covers the search.
- **Header.** Clear over the picture, dark while the picture scrolls past, porcelain after it or when a panel opens.

### The camera move

"Look closer" moves from the whole armchair to its buttoned back, the folds of leather and the grain, then back. It works with the buttons, the named steps, a mouse drag, a sideways swipe, the arrow keys, Home, End and Escape. Vertical swipes still scroll the page. On wide screens the words step aside while the camera is close, and come back when it closes.

- Every frame is a separate 3D render along one camera path: 16 for wide screens and 16 for phones. It is not one picture enlarged. Between two frames the site scales and blends them so the lens stays in place. The arithmetic is in `frontend/lib/camera-path.ts` and is tested.
- The chair is in the catalogue (Stone & Beam Leila, listing B07P5LMG21), and the picture links to it. The frames are renders of its 3D model, and the close-up says so in view. The leather is the model's own surface. The studio, lights and camera are Specora's.
- With a mouse, the chair turns up to 5 degrees as the pointer crosses the picture. These are 13 more renders, so the reflections travel across the glass as they would on an object.
- No frame is fetched until someone moves the pointer over the picture or asks to look closer.
- With reduced motion there is no turn and no zoom, and only the four still close-ups are fetched. If they fail to load, the picture stays and a line says so.

`render_cinema.py` is the scene and the camera path. Run `pack_cinema.py` on its output.

## Motion

Short, eased and never needed to understand the page. There is no animation library and no WebGL.

- Sections rise a little as they scroll into view. Text only moves and never fades, so it is always readable.
- On hover, a product shifts 6 px, its stage changes tone and the corner marks appear.
- Panels slide from their edge. Adding to the cart changes the button to "Added" and the count ticks over.
- `prefers-reduced-motion` switches all of it off.

## Rules worth keeping

- The strip "Demonstration shop · Real product records from 2021 · No purchases available" is on every page (shorter on phones). The footer carries the licence and credit.
- Nothing floats over products except the comparison tray, and only after something is chosen.
- "Not listed" is set in italics so it can't be read as "No". In a comparison, a row that no product lists is named once under the table.
- The comparison marks only plain measures: lowest price, lightest, most storage, largest battery. RAM, megapixels and refresh rate are shown without a winner, because more of them proves little.
- On wide screens the page makes room for Shoppie, so the results it changes stay visible.
- No invented discounts, ratings, popularity or delivery promises.
