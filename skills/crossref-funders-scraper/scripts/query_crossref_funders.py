#!/usr/bin/env python3
"""Run the Crossref Funders Scraper Apify Actor from the command line.

Standard library only. Prints dataset rows as JSON. Use --dry-run to see the
exact request and cost cap without making a paid call. The optional local
filters (--name, --location, --funder-id) filter the rows returned by the
Actor and do not increase the charge.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~crossref-funders-scraper"
API_BASE = "https://api.apify.com/v2"
PRICE_PER_RESULT_USD = 0.002
START_PRICE_USD = 0.00005
MAX_RESULTS_LIMIT = 1000
DEFAULT_QUERY = "health"


def build_payload(args: argparse.Namespace) -> dict:
    query = (args.query or "").strip()
    if not query:
        query = DEFAULT_QUERY
    if len(query) > 2000:
        raise ValueError("--query is too long (2000 characters max)")
    if not 1 <= args.max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(f"--max-results must be between 1 and {MAX_RESULTS_LIMIT}")
    return {"query": query, "maxResults": args.max_results}


def cost_cap(payload: dict, max_charge_usd: float | None) -> float:
    if max_charge_usd is not None:
        if max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    estimate = payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD
    return round(max(START_PRICE_USD, estimate), 5)


def local_filters(rows: list, name: str = "", location: str = "",
                  funder_id: str = "") -> list:
    nm = (name or "").strip().lower()
    loc = (location or "").strip().lower()
    fid = (funder_id or "").strip().lower()
    kept = []
    for row in rows:
        if nm and nm not in str(row.get("name") or "").lower():
            continue
        if loc and loc not in str(row.get("location") or "").lower():
            continue
        if fid and fid not in str(row.get("funder_id") or "").lower():
            continue
        kept.append(row)
    return kept


def run_request(payload: dict, cap: float, timeout: int, token: str,
                base: str = API_BASE) -> list:
    query = urllib.parse.urlencode({"timeout": timeout, "maxTotalChargeUsd": cap})
    url = f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "crossref-funders-scraper-skill/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Run the Crossref Funders Scraper Apify Actor and print JSON rows.",
        epilog=(
            "Cost: $0.002 per returned funder plus a $0.00005 Actor Start event on the "
            "Apify Free plan at 512 MB. A run with zero matching funders returns an "
            "empty dataset and still charges the start event."
        ),
    )
    p.add_argument("--query", default=DEFAULT_QUERY,
                   help='Crossref search text, e.g. "health", "cancer" or "gates" (default health).')
    p.add_argument("--max-results", type=int, default=10,
                   help="Maximum funders to return (1-1000, default 10).")
    p.add_argument("--name", default="",
                   help="Local filter: keep rows whose funder name contains this text.")
    p.add_argument("--location", default="",
                   help="Local filter: keep rows whose location contains this text, e.g. 'United'.")
    p.add_argument("--funder-id", default="",
                   help="Local filter: keep rows whose funder_id contains this text.")
    p.add_argument("--max-charge-usd", type=float,
                   help="Explicit maxTotalChargeUsd cap. Default is maxResults * $0.002 + $0.00005.")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the request body and cost cap without calling Apify.")
    p.add_argument("--output", default=None,
                   help="Write the returned JSON rows to this file.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        estimate = round(payload["maxResults"] * PRICE_PER_RESULT_USD + START_PRICE_USD, 5)
        cap = cost_cap(payload, args.max_charge_usd)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "actor": ACTOR,
            "body": payload,
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "local_filters": {
                "name": (args.name or "").strip(),
                "location": (args.location or "").strip(),
                "funder_id": (args.funder_id or "").strip(),
            },
            "note": (
                "The Actor sends query and rows to the Crossref funders endpoint. Local "
                "filters run after the paid call. A query with zero matches returns an "
                "empty dataset and still charges the start event."
            ),
        }, indent=2))
        return 0

    token = args.token or os.environ.get("APIFY_TOKEN")
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        rows = run_request(payload, cap, args.timeout, token)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rows = local_filters(rows, args.name, args.location, args.funder_id)
    text = json.dumps(rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
