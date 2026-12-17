# Actor inputs and behavior

The Actor calls the public Crossref funders endpoint, takes up to `maxResults` items from the response and pushes each item as one dataset record. It reads two optional input keys.

## Input keys

| Key | Type | Schema default | Behavior |
| --- | --- | --- | --- |
| `query` | string | `"health"` | Trimmed and HTML-cleaned. Sent as the Crossref `query` parameter. An empty or missing value falls back to `health`. |
| `maxResults` | integer | `25` | Maximum rows pushed. Sent as the Crossref `rows` parameter and used to slice the returned items. The schema declares minimum 1 and maximum 1000. An API payload with no `maxResults` key uses 50 in the handler code. |

The Apify Console prefills `{"query": "health", "maxResults": 10}` from the schema prefill values. A REST or SDK payload with neither key behaves like the schema default query with 50 rows because of the code fallback.

## Request mapping

- Source request: `GET https://api.crossref.org/funders?query=<query>&rows=<maxResults>`, with the query encoded by `urllib.parse.quote_plus` and the values interpolated directly into the URL.
- Request headers: `user-agent: Mozilla/5.0 (compatible; ApifyRegistryScraper/1.0)` and `accept: application/json,text/javascript,*/*`.
- Timeout per attempt: 75 seconds, redirects followed.
- Retries: up to 3 attempts for network errors and non-200 responses, waiting 2 then 4 seconds (`2 * (attempt + 1)`).
- After 3 failed attempts the fetch returns `None` and the run pushes zero rows without raising an error. Non-200 responses log a warning with up to 180 characters of the response body.
- Parsing: `message.items` is sliced to `maxResults`. Each item is mapped into the eight fields documented in [output-fields.md](output-fields.md).
- Output: one dataset item per returned funder.

## Query behavior

Crossref query terms are ranked by relevance by the Crossref API, not filtered by exact match. On 2026-12-17 the endpoint reported these totals:

| Query | `total-results` | First item |
| --- | --- | --- |
| `health` | 2,070 | Healthwise |
| `cancer` | 746 | Canceropôle PACA |
| `gates` | 7 | Gates Family Foundation |
| `zzzz` | 0 | none |

A query with zero results returns an empty `items` array, so the Actor finishes with an empty dataset and charges only the start event. There is no `no_results` sentinel row.

## Permissions

The Actor requests limited permissions with `datasets.write` only. It needs no Crossref credentials and interacts with no user accounts.

## Pricing and charge caps

The current pay-per-event pricing table started 2026-11-04. Prices in USD:

| Plan | `apify-actor-start` | `apify-default-dataset-item` |
| --- | --- | --- |
| Free | `$0.00005` | `$0.002` |
| Bronze | `$0.000045` | `$0.0018` |
| Silver | `$0.0000425` | `$0.0017` |
| Gold | `$0.00004` | `$0.0016` |

The start event is one-time per run at the default 512 MB memory. At Free prices the worst-case cap by `maxResults` is:

| `maxResults` | Cap (`maxResults * $0.002 + $0.00005`) |
| --- | --- |
| 1 | `$0.00205` |
| 3 | `$0.00605` |
| 10 | `$0.02005` |
| 25 | `$0.05005` |
| 1000 | `$2.00005` |

The `maxResults` limit controls both dataset size and result-event spend. Pass `maxTotalChargeUsd` in the URL query string of the Apify REST call, never in the JSON body. The bundled CLI defaults the cap to the formula above and accepts `--max-charge-usd` for an explicit cap.

## Direct synchronous API example

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~crossref-funders-scraper/run-sync-get-dataset-items?timeout=300&maxTotalChargeUsd=0.02005" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"health","maxResults":10}'
```

A live 3-row run on 2026-12-17 (`4OwLbbLYAJz1RK9fE`) returned HTTP 201 with three dataset items. A zero-result run with query `zzzzq` returned HTTP 201 with an empty array.
