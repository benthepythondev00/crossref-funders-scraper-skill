# Crossref Open Funder Registry notes

The Actor reads the public funder endpoints of the [Crossref REST API](https://api.crossref.org/), which serve the [Crossref Open Funder Registry](https://gitlab.com/crossref/open_funder_registry):

- Search endpoint: `https://api.crossref.org/funders?query=<text>&rows=<n>`
- Singleton endpoint: `https://api.crossref.org/funders/<funder_id>`
- Documentation: `https://www.crossref.org/documentation/funder-registry/`
- Registry data repository: `https://gitlab.com/crossref/open_funder_registry`

The endpoints need no authentication and return JSON. They are the same public endpoints the Actor fetches, so direct reads and Actor rows agree on source facts.

## Response shape

The search response wraps results in `message`:

- `message.total-results`: total matching funders for the query.
- `message.items[]`: matching funder objects with `id`, `name`, `location`, `uri`, `alt-names` and `tokens`.
- The singleton response wraps one funder in `message` with the same keys.

The Actor requests `rows=maxResults` and keeps at most `maxResults` items from the first response. It does not use Crossref offset or cursor pagination.

## Dated snapshot (2026-12-17)

- Total funder records (`rows=0`): 45,761
- `query=health`: 2,070 matches, first `Healthwise` (`100013970`)
- `query=cancer`: 746 matches, first `Canceropôle PACA`
- `query=gates`: 7 matches, first `Gates Family Foundation`
- `query=zzzz`: 0 matches
- `query=health&rows=1000`: returned 1,000 items of 2,070 total
- Singleton `https://api.crossref.org/funders/100013970`: `id` 100013970, name Healthwise, location United States, URI `https://doi.org/10.13039/100013970`, with alternate names present

Counts are dated observations and move as funders are added or merged. The Actor always fetches live data at run time.

## What the rows do and do not cover

- A row describes one funder in the registry: identity, name, location, DOI URI, alternate names and search tokens.
- Rows do not contain awarded grants, funding amounts, grant IDs, project titles or publications. For those, use the funder ID with Crossref funding metadata or another grant data source.
- Search is relevance-ranked and fuzzy. A topic query can return funders whose names only loosely match the words, and an exact organization name can still appear after other matches. Verify with `name`, `alt_names`, `location` and `uri`, and resolve the exact ID with the singleton endpoint when precision matters.
- `tokens` is a flattened list produced by Crossref and can repeat words. Treat it as a search aid, not a normalized keyword set.
- Score and ranking position are not returned in the dataset row. The Actor does not add a rank or score field.

## Reuse notes

Crossref publishes the Open Funder Registry under a CC0 license, as stated on the Crossref funder registry documentation page: the registry is freely downloadable and can be integrated into other systems. Keep `source`, `funder_id` and `uri` with redistributed rows, and link back to the registry documentation so records remain traceable. For one-off lookups of a known funder ID, call the singleton endpoint directly instead of paying for an Actor run.
