"""Offline tests for the Crossref Funders Scraper agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "crossref-funders-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_crossref_funders.py"
ACTOR_URL = "https://apify.com/benthepythondev/crossref-funders-scraper"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import query_crossref_funders as q  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "crossref-funders-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        for word in ("Crossref", "Funder", "Apify"):
            self.assertIn(word, desc)

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("references/output-fields.md", self.body)
        self.assertIn("references/crossref-funders-api.md", self.body)
        self.assertIn("examples/real-sample-output.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD, ROOT / "README.md", ROOT / "llms.txt",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "crossref-funders-api.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            self.assertNotIn("github.io", text)
            self.assertNotIn("stripe.com", text)
            self.assertNotIn("gumroad", text)
            self.assertNotIn("rapidapi", text.lower())
            self.assertNotIn("paypal.com", text.lower())
            self.assertNotIn("api.market", text.lower())
            self.assertNotIn("whop.com", text.lower())

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn("0.002", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("maxResults", self.text)
        self.assertIn("query", self.text)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            query="health", max_results=10, name="", location="",
            funder_id="", max_charge_usd=None, timeout=300, token=None,
            dry_run=True, output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_and_validation(self):
        payload = q.build_payload(self.args())
        self.assertEqual(payload, {"query": "health", "maxResults": 10})
        self.assertEqual(q.build_payload(self.args(query="  cancer  "))["query"], "cancer")
        self.assertEqual(q.build_payload(self.args(query=" "))["query"], "health")
        self.assertEqual(q.build_payload(self.args(query=""))["query"], "health")
        self.assertEqual(q.build_payload(self.args(max_results=1))["maxResults"], 1)
        self.assertEqual(q.build_payload(self.args(max_results=1000))["maxResults"], 1000)
        self.assertEqual(set(q.build_payload(self.args())), {"query", "maxResults"})
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=0))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(max_results=1001))
        with self.assertRaises(ValueError):
            q.build_payload(self.args(query="x" * 2001))

    def test_cost_cap(self):
        self.assertEqual(q.cost_cap({"maxResults": 10}, None), 0.02005)
        self.assertEqual(q.cost_cap({"maxResults": 1}, None), 0.00205)
        self.assertEqual(q.cost_cap({"maxResults": 3}, None), 0.00605)
        self.assertEqual(q.cost_cap({"maxResults": 25}, None), 0.05005)
        self.assertEqual(q.cost_cap({"maxResults": 1000}, None), 2.00005)
        self.assertEqual(q.cost_cap({"maxResults": 10}, 0.25), 0.25)
        with self.assertRaises(ValueError):
            q.cost_cap({"maxResults": 10}, 0)
        with self.assertRaises(ValueError):
            q.cost_cap({"maxResults": 10}, -1)

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "health", "--max-results", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {"query": "health", "maxResults": 5})
        self.assertEqual(out["max_total_charge_usd"], 0.01005)
        self.assertEqual(out["estimated_cost_usd"], 0.01005)
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "cancer",
             "--max-results", "20", "--name", "National", "--location", "United",
             "--funder-id", "5011", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {"query": "cancer", "maxResults": 20})
        self.assertEqual(out["max_total_charge_usd"], 0.04005)
        self.assertEqual(out["local_filters"], {
            "name": "National", "location": "United", "funder_id": "5011",
        })

    def test_invalid_max_results_exits_2(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "health", "--max-results", "0", "--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("between 1 and 1000", proc.stderr)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--query", "health", "--max-results", "1"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_local_filters(self):
        rows = [
            {"funder_id": "100013970", "name": "Healthwise", "location": "United States"},
            {"funder_id": "501100000960", "name": "Healthway", "location": "Australia"},
            {"funder_id": None, "name": None, "location": None},
        ]
        self.assertEqual(len(q.local_filters(rows, name="health")), 2)
        self.assertEqual(q.local_filters(rows, location="austral")[0]["funder_id"], "501100000960")
        self.assertEqual(q.local_filters(rows, funder_id="100013970")[0]["name"], "Healthwise")
        self.assertEqual(len(q.local_filters(rows, name="health", location="united")), 1)
        self.assertEqual(len(q.local_filters(rows, name="healthwise", location="Australia")), 0)
        self.assertEqual(len(q.local_filters(rows)), 3)


class BundleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/crossref-funders-scraper")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["actor_id"], "2ktaKFtloIuyd3HWj")
        prices = {e["event"]: e["price_usd"] for e in snap["pricing_events"]}
        self.assertEqual(prices.get("apify-default-dataset-item"), 0.002)
        self.assertEqual(prices.get("apify-actor-start"), 0.00005)

    def test_sample_output(self):
        rows = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["funder_id"], "100013970")
        self.assertEqual(rows[0]["name"], "Healthwise")
        self.assertEqual(rows[1]["name"], "Healthway")
        self.assertEqual(rows[2]["name"], "Healthline")
        required = {"funder_id", "name", "location", "uri",
                    "alt_names", "tokens", "source", "search"}
        for row in rows:
            self.assertEqual(set(row), required)
            self.assertEqual(row["source"], "Crossref Funders")
            self.assertEqual(row["search"], "health")
            self.assertTrue(row["uri"].startswith("https://doi.org/10.13039/"))
            self.assertTrue(row["location"])
            self.assertTrue(row["name"])
            self.assertIsInstance(row["alt_names"], list)
            self.assertIsInstance(row["tokens"], list)

    def test_example_inputs(self):
        allowed = {"query", "maxResults"}
        health = json.loads((SKILL_DIR / "examples" / "input-health.json").read_text(encoding="utf-8"))
        self.assertEqual(health, {"query": "health", "maxResults": 3})
        cancer = json.loads((SKILL_DIR / "examples" / "input-cancer.json").read_text(encoding="utf-8"))
        self.assertEqual(cancer, {"query": "cancer", "maxResults": 10})
        for payload in (health, cancer):
            self.assertTrue(set(payload).issubset(allowed))
            self.assertTrue(1 <= payload["maxResults"] <= 1000)

    def test_reference_matches_dated_facts(self):
        text = (SKILL_DIR / "references" / "crossref-funders-api.md").read_text(encoding="utf-8")
        for needle in ("45,761", "2,070", "746", "CC0", "10.13039", "api.crossref.org/funders"):
            self.assertIn(needle, text)
        skill_text = SKILL_MD.read_text(encoding="utf-8")
        for needle in ("45,761", "0.002", "0.0016", "10.13039"):
            self.assertIn(needle, skill_text)


if __name__ == "__main__":
    unittest.main()
