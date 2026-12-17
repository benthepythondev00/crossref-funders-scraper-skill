---
name: crossref-funders-scraper
description: Search the Crossref Open Funder Registry and return structured funder rows with funder ID, name, location, DOI URI, alternate names and registry tokens through the Crossref Funders Scraper Apify Actor. Use for funder discovery, research funding maps, grant metadata enrichment, funder ID lookup prep and open-data exports.
---

# Crossref Funders Scraper

## What this skill does

Crossref Funders Scraper runs the public [Crossref Funders Scraper - Research Funding Data Apify Actor](https://apify.com/benthepythondev/crossref-funders-scraper) and returns one structured JSON row per matching funder from the [Crossref Open Funder Registry](https://gitlab.com/crossref/open_funder_registry). Each row carries `funder_id`, `name`, `location`, `uri`, `alt_names`, `tokens`, `source` and `search`. Use it when a task asks for funders matching a topic, agency or foundation, funder IDs for Crossref deposit metadata, funder DOI links, alternate names for matching, or a starter list for a research funding map.

The Actor calls the public `https://api.crossref.org/funders` search endpoint over plain HTTPS. It needs no Crossref, institutional or source API key. It returns funder registry metadata, not awarded grants, grant amounts, project titles or funded papers. Use the `funder_id` or `uri` in each row to resolve a single funder record or to join other funding metadata.

## Output fields

| Field | Type | Meaning |
| --- | --- | --- |
| `funder_id` | string | Numeric Funder Registry ID, e.g. `100013970` |
| `name` | string | Primary funder name, HTML-cleaned |
| `location` | string | Country or region text as published, e.g. `United States` |
| `uri` | string | Funder DOI link, e.g. `https://doi.org/10.13039/100013970` |
| `alt_names` | array or null | Alternate names from the API `alt-names` list |
| `tokens` | array or null | Normalized search tokens published by the API |
| `source` | string | Always `Crossref Funders` |
| `search` | string | Query text sent in the run, trimmed |

The Open Funder Registry held 45,761 funders on 2026-12-17. Full field notes, the API mapping and sample rows are in [references/output-fields.md](references/output-fields.md). A query with no matching funders returns an empty dataset, not an error row.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/crossref-funders-scraper-skill --skill crossref-funders-scraper -y
```

3. Or connect to the Actor directly through the Apify MCP server:

`https://mcp.apify.com/?tools=benthepythondev/crossref-funders-scraper`

## Cost rule

The Actor charges `$0.002` per funder saved to the dataset on the Apify Free plan (`$2.00` per 1,000 results) plus a `$0.00005` one-time Actor Start event at the default 512 MB memory. Paid Apify plans pay less per result: `$0.0018` on Bronze, `$0.0017` on Silver and `$0.0016` on Gold, with start events of `$0.000045`, `$0.0000425` and `$0.00004`. The Store markdown twin displays `from $1.60 / 1,000 results`. Before the first paid run, state the estimated cost (3 funders is about `$0.00605`, 10 funders about `$0.02005`, 1,000 funders about `$2.00005`) and cap the run with `maxTotalChargeUsd`. The bundled script sets the cap to `maxResults * $0.002 + $0.00005` and accepts `--max-charge-usd`.

A run that matches no funders returns an empty dataset and still charges the start event. A failed upstream request after three attempts also returns an empty dataset. Keep the query short and specific while testing, and read `total-results` from the API when you need the size of a result set.

## Quick start with the bundled script

The script uses only the Python standard library.

```bash
export APIFY_TOKEN=...
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query health --max-results 10
```

Preview the request and cost cap without spending:

```bash
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query health --max-results 10 --dry-run
```

Search and filter returned rows locally without extra Actor cost:

```bash
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query cancer --max-results 100 --location United --name National
```

Useful flags: `--query` (default `health`), `--max-results` (1 to 1000), `--name`, `--location`, `--funder-id`, `--max-charge-usd`, `--timeout`, `--output rows.json`, `--token`, `--dry-run`. Run `--help` for the full list.

## Actor inputs

The Actor reads two keys (see [references/actor-inputs.md](references/actor-inputs.md)):

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `query` | string | `"health"` | Search text sent to Crossref as the `query` parameter. Empty or missing input falls back to `health`. |
| `maxResults` | integer | `25` in the schema | Maximum rows saved, 1 to 1000. Passed as Crossref `rows` and slices the returned items. An API payload that omits the key falls back to 50 in code. |

The Console prefills `{"query": "health", "maxResults": 10}`. Pass `query` explicitly for topic, agency, foundation or company names.

Direct synchronous API example:

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~crossref-funders-scraper/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.02005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"health","maxResults":10}'
```

`maxTotalChargeUsd` goes in the URL query string, never in the JSON body.

## Registry facts and limits

- **Dated totals (2026-12-17):** 45,761 funder records in the Open Funder Registry. Search counts on the same day: `health` 2,070, `cancer` 746, `gates` 7, and a non-matching term returns 0. Counts move as funders are added or merged.
- **Fuzzy relevance search, not an exact filter:** Crossref ranks funders by relevance to the query words. Results include loose matches (for example `health` returns Healthwise, Healthway and Healthline first), so check `name`, `alt_names` and `location` before treating a row as the funder you meant.
- **One request per run:** the Actor sends one Crossref request with `rows=maxResults` and does not paginate. To pull beyond one response, narrow the query or raise `maxResults` up to 1000 per run.
- **Empty runs succeed:** a query with no matching funders returns an empty dataset and pushes no sentinel row. The start event is still charged. A network failure after three attempts also leaves the dataset empty.
- **Metadata only:** rows identify funders and their registry URLs. They do not include awarded grants, funding amounts, project titles or publications. Use the funder ID with Crossref funding metadata or other grant sources for awards.
- **Cleaning rules:** the Actor unescapes HTML entities and strips tags in `name` and `location`; `alt_names` and `tokens` pass through as arrays from Crossref. The `tokens` list repeats words and includes variants, so treat it as search data, not a unique keyword list.
- **Funder URIs:** the sampled rows all use the `10.13039` DOI prefix and a URI shaped like `https://doi.org/10.13039/<funder_id>`.

## Workflow

1. Pick a short, specific query (`health`, `cancer`, `gates` or an agency name) and keep `maxResults` small while exploring.
2. Estimate the cost from `maxResults`, state it, and run with `maxTotalChargeUsd` set.
3. Check `name`, `alt_names` and `location` for each row to confirm the match. Use the bundled local filters to trim a larger response after the run.
4. Keep `funder_id` and `uri` with every row so records can be traced to the registry and joined to Crossref funding metadata.
5. For one exact funder, resolve `https://api.crossref.org/funders/{funder_id}` directly with no Actor charge and no pagination.
6. Keep the Open Funder Registry CC0 attribution and the source fields with redistributed rows.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, request mapping, limits, retry behavior, empty results and cost caps.
- [references/output-fields.md](references/output-fields.md): every field, the Crossref API mapping and three live sample rows.
- [references/crossref-funders-api.md](references/crossref-funders-api.md): Crossref endpoint, CC0 license, dated totals, query examples, singleton lookup and reuse notes.
- [examples/input-health.json](examples/input-health.json): runnable health query Actor input.
- [examples/input-cancer.json](examples/input-cancer.json): runnable cancer query Actor input.
- [examples/real-sample-output.json](examples/real-sample-output.json): three real rows from a successful Actor run on 2026-12-17.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Crossref Funders Scraper on Apify](https://apify.com/benthepythondev/crossref-funders-scraper). Related Apify Actors: [Crossref Papers Scraper](https://apify.com/benthepythondev/crossref-papers-scraper), [Crossref Journals Scraper](https://apify.com/benthepythondev/crossref-journals-scraper), [Crossref Funders Search Scraper](https://apify.com/benthepythondev/crossref-funders-search-scraper).
