# Evidence-grounded answers

Retrieval-augmented generation is used to **explain**, never to decide which products qualify.

```mermaid
flowchart LR
    M[Message] --> I[Intent and state change]
    I --> R[Filter and retrieve]
    R --> E[Evidence: field, value, source row]
    E --> C[Claims, each citing evidence]
    C --> V{Supported?}
    V -->|yes| A[Answer with citations]
    V -->|no| X[Dropped]
```

## Evidence

One item is one fact: product, field, displayed value, source, catalogue record and row, and stored document. A missing value is evidence too. Its value is "Not listed", and the answer says so. When a specification is not listed but the listing's own text mentions the subject, that sentence is quoted and cited as the listing's words.

Each source carries its name, licence and credit, shown under "Where this comes from".

## Writing the answer

- **Default: rules.** Sentences are built from evidence. No model or key is needed.
- **Optional: a model.** Set `GENERATION_PROVIDER=openai_compatible` with a base URL and model name. The model receives only the question and the evidence, and returns sentences with evidence IDs.

All sentences pass the same validation. If any sentence from a model fails, the whole model answer is discarded and the rule-based one is used.

If the model fails or is too slow, the rules write the answer, the model is not asked again for that message, and Shoppie says the optional model isn't answering.

## Follow-up questions

| The shopper says | What happens |
|---|---|
| "Which one has the better battery?", "what about the camera?", "what is the trade-off?" | The phones just shown are compared, on that field or on every measurable one. A missing value is named |
| "Show me cheaper alternatives" | Lowest price first, with every requirement kept. If nothing costs less than what was shown, it says so |
| "Alternatives to the Alder Pro 4G", "something cheaper than this one" | In-stock phones near that price, or below it, with the same 5G support and every requirement kept |
| "Which one…" with nothing shown | It asks what to compare instead of guessing |

These answers are worded from facts like any other, and none of them changes which products are eligible.

## Validation rejects

- a missing or unknown citation
- a number that is not in the cited evidence or in the shopper's own request
- a product name that is not cited
- a topic whose field is not cited, such as warranty or NFC
- a yes or no that contradicts the cited value
- praise, running time, benchmarks, reviews, discounts and other claims a catalogue cannot support

Limits: when one sentence cites the same yes/no field for several phones, it does not check which phone each word refers to. It is pattern-based, so a model could still phrase something misleading that no pattern covers.

## Specification questions

"What does IP68 mean?" retrieves a guide by its terms, then by meaning. The guide text is quoted unchanged. Guides never count as evidence about a product. "What is the thread count of the first one?" asks about that product, so it is answered from its record, not from a guide.

## Model-assisted reading of requests

Rules read the message first. A configured model is asked only when words are left over. A value it proposes is accepted only if the schema allows it and the shopper wrote it. Where both read the same field, the rules win.

## Status

The model path is tested with simulated responses only, including failures and bad output. **No real language model has been evaluated.**
