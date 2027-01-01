# Development history

## Prototype (Streamlit, previously "ShopCircle")

The first version was a single Streamlit app over an Excel catalogue. It used **Ollama with Llama 3.2, running on the developer's machine**, to turn a shopping request into structured JSON. The app called `http://localhost:11434/api/chat` at temperature 0 with a JSON schema, and fell back to regular expressions when Ollama was not running.

It already had the idea this project is built on: the model interprets, and deterministic code filters and ranks.

It is kept in `legacy/streamlit_prototype/` with its original README, tests and screenshots. Its instructions, including installing Ollama, apply only to that folder.

## Shopping platform (this version)

**Ollama and Llama 3.2 are not used or needed.** Requests are read by rules, with an optional provider-independent model.

| Kept | Changed |
|---|---|
| Unknown values never satisfy a must-have | Filtering moved from pandas to SQL |
| Preference formula and price tie-break | Added the "Balanced" and "Performance" tiers, which the prototype scored as zero |
| Megapixels never rank cameras | Out-of-stock phones are listed last in "Best match" |
| Explanations are generated from catalogue values | Explanations are now shown, with sources |
| Compare three phones, "Not listed" | Cart and conversation persist in a database |
| Checkout is only a preview | Out-of-stock phones cannot be added to the cart |
| The name Shoppie | Streamlit replaced by Next.js and FastAPI |

Requests the prototype misread without Ollama, such as "at least 8GB RAM", "under 25k" and "without NFC", are listed in [REPOSITORY_AUDIT.md](REPOSITORY_AUDIT.md) and are now covered by tests.
