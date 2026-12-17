# Crossref Funders Scraper: Agent Skill (SKILL.md) for coding agents

Crossref Funders Scraper is an Apify Actor that searches the public Crossref Open Funder Registry and returns one structured row per matching funder with funder ID, name, location, DOI URI, alternate names and search tokens. This repository packages it as a portable agent skill (`skills/crossref-funders-scraper/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can look up funders, enrich research grant metadata and build funding maps without writing API glue.

The skill teaches an agent when to use the Actor, which input keys it reads, what each paid run costs and how to cap it. The bundled Python script uses only the standard library, prints JSON rows, applies local filters for name, location and funder ID, and can write rows to a file.

## Install

```bash
npx skills add benthepythondev00/crossref-funders-scraper-skill --skill crossref-funders-scraper -y
```

Requires an Apify API token in `APIFY_TOKEN` (or the Apify CLI sign-in) for live runs. A dry run needs no token.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query health --max-results 10
```

Preview the exact request and cost cap without spending:

```bash
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query health --max-results 10 --dry-run
```

Search and filter returned rows locally without extra Actor cost:

```bash
python3 skills/crossref-funders-scraper/scripts/query_crossref_funders.py \
  --query cancer --max-results 100 --location United --name National
```

The Actor is billed at `$0.002` per returned funder plus a `$0.00005` Actor Start event on the Apify Free plan at the default 512 MB memory ($2.00 per 1,000 results; paid plans pay `$0.0018` on Bronze, `$0.0017` on Silver and `$0.0016` on Gold). The Store markdown twin shows `from $1.60 / 1,000 results`. State the estimated cost before the first paid run and keep the `maxTotalChargeUsd` cap. A query with zero matches returns an empty dataset and still charges the start event.

## What is inside

| File | Contents |
| --- | --- |
| [skills/crossref-funders-scraper/SKILL.md](skills/crossref-funders-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, `description`) and progressive disclosure to references. |
| [skills/crossref-funders-scraper/scripts/query_crossref_funders.py](skills/crossref-funders-scraper/scripts/query_crossref_funders.py) | Standard-library CLI: validates inputs, estimates cost, enforces a charge cap, calls the Apify REST API, applies local filters and prints or saves JSON rows. |
| [skills/crossref-funders-scraper/references/actor-inputs.md](skills/crossref-funders-scraper/references/actor-inputs.md) | Actor input keys, request mapping, limits, retry behavior, errors and cost caps. |
| [skills/crossref-funders-scraper/references/output-fields.md](skills/crossref-funders-scraper/references/output-fields.md) | Every output field with its API source, cleaning rules, empty-run behavior and live sample rows. |
| [skills/crossref-funders-scraper/references/crossref-funders-api.md](skills/crossref-funders-scraper/references/crossref-funders-api.md) | Crossref endpoints, CC0 license, dated totals, query examples, singleton lookup and reuse notes. |
| [skills/crossref-funders-scraper/examples/real-sample-output.json](skills/crossref-funders-scraper/examples/real-sample-output.json) | Three real rows from a successful Actor run on 2026-12-17. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and fails on drift with `--check`. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, links, script mapping, cost caps, local filters, snapshot consistency and sample rows. |

## Data source and limits

The Actor calls `https://api.crossref.org/funders` over HTTPS. No Crossref, institutional or source API key is needed. The Open Funder Registry held 45,761 funders on 2026-12-17.

- The Actor returns eight fields: `funder_id`, `name`, `location`, `uri`, `alt_names`, `tokens`, `source` and `search`. It does not return awarded grants, funding amounts or project titles.
- `query` is passed to Crossref as a relevance-ranked search term, not an exact filter. Healthwise, Healthway and Healthline come first for `health` on 2026-12-17.
- `maxResults` is 1 to 1000 in the schema and is sent as the Crossref `rows` parameter. The Actor makes one request per run and does not paginate.
- A zero-result query returns an empty dataset with no sentinel row. A failed upstream request after three attempts also ends with zero rows.
- `tokens` repeats words and includes variants as published by Crossref. Treat it as search data, not a unique keyword list.
- For one exact funder, call `https://api.crossref.org/funders/{funder_id}` directly with no Actor charge.

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and confirms the committed metadata still matches the live Actor.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read pricing or connect it through MCP:

- Actor page: https://apify.com/benthepythondev/crossref-funders-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/crossref-funders-scraper
- Markdown twin: https://apify.com/benthepythondev/crossref-funders-scraper.md

Related Apify Actors: [Crossref Papers Scraper](https://apify.com/benthepythondev/crossref-papers-scraper), [Crossref Journals Scraper](https://apify.com/benthepythondev/crossref-journals-scraper), [Crossref Funders Search Scraper](https://apify.com/benthepythondev/crossref-funders-search-scraper).

## License

MIT for the skill package and scripts. Crossref publishes the Open Funder Registry under CC0; keep the source attribution and registry link when redistributing rows.
