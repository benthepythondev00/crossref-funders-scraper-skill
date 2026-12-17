# Output fields

Every matched row is pushed as one JSON object with eight keys. The Actor maps six fields from the Crossref funders response and adds a source label and the input query.

| Field | Type | API key | Notes |
| --- | --- | --- | --- |
| `funder_id` | string | `id` | Numeric Funder Registry ID as string, e.g. `100013970`. |
| `name` | string | `name` | Primary funder name. HTML entities are unescaped, tags are stripped and whitespace is collapsed. |
| `location` | string | `location` | Country or region text as published. Same cleaning as `name`. |
| `uri` | string | `uri` | Funder DOI link, e.g. `https://doi.org/10.13039/100013970`. |
| `alt_names` | array or null | `alt-names` | Alternate names list. Passed through as returned. |
| `tokens` | array or null | `tokens` | Search tokens published by Crossref. Passed through as returned and may repeat words. |
| `source` | string | literal | Always `Crossref Funders`. |
| `search` | string | literal | Input query after trimming and cleaning. |

Field order in the dataset row follows the mapping above. Empty or missing API values map to `null`; the cleaning function returns `None` for blank strings.

## Empty run behavior

A run that matches no funders returns an empty dataset and pushes no item. There is no `no_results` sentinel row. The start event is still charged. An upstream failure after three attempts also ends with zero rows.

## Live sample rows

These three rows were returned by a successful Actor run (`4OwLbbLYAJz1RK9fE`, build `SjPiCrFXmWMdYkJmt`, 2026-12-17T16:14:19Z) with input `{"query":"health","maxResults":3}`. They are copied unchanged into [examples/real-sample-output.json](../examples/real-sample-output.json).

```json
[
  {
    "funder_id": "100013970",
    "name": "Healthwise",
    "location": "United States",
    "uri": "https://doi.org/10.13039/100013970",
    "alt_names": [
      "Ignite Healthwise, LLC.",
      "Healthwise Inc.",
      "Health Systems Incorporated",
      "Healthwise, Incorporated"
    ],
    "tokens": [
      "healthwise",
      "ignite",
      "healthwise",
      "llc",
      "healthwise",
      "inc",
      "health",
      "systems",
      "incorporated",
      "healthwise",
      "incorporated"
    ],
    "source": "Crossref Funders",
    "search": "health"
  },
  {
    "funder_id": "501100000960",
    "name": "Healthway",
    "location": "Australia",
    "uri": "https://doi.org/10.13039/501100000960",
    "alt_names": [
      "Western Australian Health Promotion Foundation",
      "Healthway Official"
    ],
    "tokens": [
      "healthway",
      "western",
      "australian",
      "health",
      "promotion",
      "foundation",
      "healthway",
      "official"
    ],
    "source": "Crossref Funders",
    "search": "health"
  },
  {
    "funder_id": "100026520",
    "name": "Healthline",
    "location": "United States",
    "uri": "https://doi.org/10.13039/100026520",
    "alt_names": [
      "Healthline Media LLC",
      "Healthline Media, Inc.",
      "Healthline Media"
    ],
    "tokens": [
      "healthline",
      "healthline",
      "media",
      "llc",
      "healthline",
      "media",
      "inc",
      "healthline",
      "media"
    ],
    "source": "Crossref Funders",
    "search": "health"
  }
]
```

The same three funders still carried identical IDs, locations, URIs and alternate names in the live Crossref API on 2026-12-17. `search` follows the input query on every run; the other fields follow the registry.
