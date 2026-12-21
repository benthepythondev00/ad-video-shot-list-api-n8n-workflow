#!/usr/bin/env python3
"""Offline tests for the ad-video shot list from product brief n8n workflow and bundle."""
from __future__ import annotations

import csv
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW_PATH = ROOT / "workflows" / "ad-video-shot-list-from-product-brief.json"
ACTOR_URL = "https://apify.com/benthepythondev/ad-video-shot-list-api"
TOOL_URL = "https://listingrail.com/tools/ad-video-shot-list/"
RUNNER_PATH = ROOT / "scripts" / "run_shot_list.py"
PROHIBITED = (
    "github.io",
    "stripe.com",
    "gumroad.com",
    "rapidapi.com",
    "paypal.com",
    "lemonsqueezy",
    "apify_api_",
)


def load_runner():
    spec = importlib.util.spec_from_file_location("run_shot_list", RUNNER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class WorkflowBundleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = json.loads(WORKFLOW_PATH.read_text(encoding="utf-8"))
        cls.nodes = {node["name"]: node for node in cls.workflow["nodes"]}
        cls.runner = load_runner()
        cls.real_rows = json.loads((ROOT / "examples" / "real-run.json").read_text(encoding="utf-8"))
        cls.sample_input = json.loads((ROOT / "examples" / "input-real-run.json").read_text(encoding="utf-8"))
        cls.sample_table = json.loads((ROOT / "examples" / "sample-shot-table.json").read_text(encoding="utf-8"))
        cls.sample_render = json.loads((ROOT / "examples" / "sample-render-payload.json").read_text(encoding="utf-8"))
        cls.snapshot = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))

    def test_workflow_shape(self):
        self.assertEqual(
            self.workflow["name"],
            "Generate ad-video shot lists and script skeletons from a product brief",
        )
        self.assertFalse(self.workflow["active"])
        self.assertEqual(self.workflow["settings"]["executionOrder"], "v1")
        self.assertEqual(self.workflow["versionId"], "ad-video-shot-list-product-brief-v1")
        expected = {
            "Daily brief run",
            "Set workflow settings",
            "Read product briefs",
            "Prepare brief requests",
            "Run Shot-List Actor",
            "Build shot rows",
            "Split shot rows",
            "Append shot table to Google Sheets",
            "Split render variants",
            "Optional render webhook",
        }
        self.assertTrue(expected.issubset(self.nodes))
        chain = [
            ("Daily brief run", "Set workflow settings"),
            ("Set workflow settings", "Read product briefs"),
            ("Read product briefs", "Prepare brief requests"),
            ("Prepare brief requests", "Run Shot-List Actor"),
            ("Run Shot-List Actor", "Build shot rows"),
            ("Split shot rows", "Append shot table to Google Sheets"),
            ("Split render variants", "Optional render webhook"),
        ]
        for source, target in chain:
            self.assertEqual(self.workflow["connections"][source]["main"][0][0]["node"], target)
        branch_names = [row["node"] for row in self.workflow["connections"]["Build shot rows"]["main"][0]]
        self.assertEqual(branch_names, ["Split shot rows", "Split render variants"])

    def test_notes_and_no_embedded_credentials(self):
        notes = [node for node in self.workflow["nodes"] if node["type"] == "n8n-nodes-base.stickyNote"]
        self.assertGreaterEqual(len(notes), 4)
        all_text = json.dumps(self.workflow)
        self.assertIn(ACTOR_URL, all_text)
        self.assertIn(TOOL_URL, all_text)
        self.assertIn("Read product briefs", all_text)
        self.assertIn("Shot Table", all_text)
        self.assertIn("Optional render webhook", all_text)
        self.assertIn("Authorization: Bearer YOUR_APIFY_TOKEN", all_text)
        self.assertIn("REPLACE_GOOGLE_SHEET_ID", all_text)
        self.assertNotIn('"credentials"', all_text)
        self.assertNotIn("apify_api_", all_text)
        for node in self.workflow["nodes"]:
            self.assertIn("position", node)
            self.assertIn("typeVersion", node)
        pin = self.workflow["pinData"]
        self.assertEqual(list(pin), ["Read product briefs", "Run Shot-List Actor"])
        self.assertEqual(pin["Read product briefs"][0]["json"]["product_brief"], self.sample_input["productBrief"])
        self.assertEqual(pin["Run Shot-List Actor"][0]["json"]["items"], self.real_rows)

    def test_set_node_matches_settings(self):
        assignments = {
            row["name"]: row
            for row in self.nodes["Set workflow settings"]["parameters"]["assignments"]["assignments"]
        }
        expected = {
            "briefColumn": "string",
            "referenceVideoColumn": "string",
            "keywordColumn": "string",
            "defaultKeyword": "string",
            "country": "string",
            "maxVideos": "number",
            "maxBriefs": "number",
            "spendBufferUsd": "number",
            "renderWebhookUrl": "string",
        }
        for name, value_type in expected.items():
            self.assertIn(name, assignments)
            self.assertEqual(assignments[name]["type"], value_type)
        self.assertEqual(assignments["briefColumn"]["value"], "product_brief")
        self.assertEqual(assignments["referenceVideoColumn"]["value"], "reference_video_url")
        self.assertEqual(assignments["maxVideos"]["value"], 1)
        self.assertEqual(assignments["maxBriefs"]["value"], 5)
        self.assertEqual(assignments["spendBufferUsd"]["value"], 0.5)
        self.assertIn("REPLACE-WITH-YOUR-RENDER-WEBHOOK", assignments["renderWebhookUrl"]["value"])

    def test_google_sheets_nodes(self):
        read = self.nodes["Read product briefs"]["parameters"]
        self.assertEqual(read["operation"], "read")
        self.assertEqual(read["documentId"]["value"], "REPLACE_GOOGLE_SHEET_ID")
        self.assertEqual(read["sheetName"]["value"], "Briefs")
        append = self.nodes["Append shot table to Google Sheets"]["parameters"]
        self.assertEqual(append["operation"], "append")
        self.assertEqual(append["documentId"]["value"], "REPLACE_GOOGLE_SHEET_ID")
        self.assertEqual(append["sheetName"]["value"], "Shot Table")
        self.assertEqual(append["columns"]["mappingMode"], "autoMapInputData")
        self.assertEqual(self.nodes["Split shot rows"]["parameters"]["fieldToSplitOut"], "rows")
        self.assertEqual(self.nodes["Split render variants"]["parameters"]["fieldToSplitOut"], "renderVariants")

    def test_http_node_maps_inputs_to_actor(self):
        node = self.nodes["Run Shot-List Actor"]
        params = node["parameters"]
        self.assertTrue(params["url"].startswith(
            "={{ 'https://api.apify.com/v2/acts/benthepythondev~ad-video-shot-list-api/run-sync-get-dataset-items"
        ))
        self.assertIn("timeout=300&memory=512&format=json&clean=true", params["url"])
        self.assertIn("maxTotalChargeUsd=", params["url"])
        self.assertIn("$json.maxTotalChargeUsd", params["url"])
        self.assertEqual(params["method"], "POST")
        self.assertEqual(params["authentication"], "genericCredentialType")
        self.assertEqual(params["genericAuthType"], "httpHeaderAuth")
        self.assertEqual(params["body"], "={{ JSON.stringify($json.actorInput) }}")
        self.assertEqual(node["onError"], "continueRegularOutput")
        self.assertNotIn("retryOnFail", node)

    def test_optional_render_node(self):
        node = self.nodes["Optional render webhook"]
        self.assertTrue(node["disabled"])
        params = node["parameters"]
        self.assertEqual(params["method"], "POST")
        self.assertEqual(params["url"], "={{ $json.renderWebhookUrl }}")
        for token in ("brief_id", "variant_id", "product_brief", "shots", "$json.shots"):
            self.assertIn(token, params["jsonBody"])
        self.assertEqual(self.sample_render[0]["shots"][0]["visual_direction"], built_direction := json.loads(json.dumps(self.sample_render))[0]["shots"][0]["visual_direction"])
        self.assertTrue(built_direction)
        for token in ("visual_direction", "voiceover_line", "on_screen_text", "shot_job"):
            self.assertIn(token, self.sample_render[0]["shots"][0])
        self.assertEqual(node["onError"], "continueRegularOutput")

    def test_code_node_harness(self):
        proc = subprocess.run(
            ["node", str(ROOT / "tests" / "workflow_code_harness.mjs")],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertIn("all checks passed", proc.stdout)

    def test_runner_build_input_and_cost(self):
        self.assertEqual(
            self.runner.build_input(self.sample_input["productBrief"], keyword="Nike", country="US", max_videos=1),
            self.sample_input,
        )
        self.assertEqual(
            self.runner.build_input("A desk", video_urls="https://example.com/a.mp4", country="gb", max_videos=3),
            {"productBrief": "A desk", "country": "GB", "maxVideos": 3, "activeStatus": "active", "videoUrls": ["https://example.com/a.mp4"]},
        )
        self.assertEqual(self.runner.estimate_cost_usd(1), 0.59005)
        self.assertEqual(self.runner.estimate_cost_usd(3), 0.77005)
        for bad in (
            {"product_brief": ""},
            {"product_brief": "x", "max_videos": 0},
            {"product_brief": "x", "max_videos": True},
            {"product_brief": "x", "country": "USA"},
        ):
            with self.assertRaises(ValueError):
                self.runner.build_input(**bad)

    def test_runner_read_briefs_csv_and_prepare(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "briefs.csv"
            path.write_text(
                "Brief ID,Product Brief,Reference Video URL,Keyword\n"
                "a,First brief,,Nike\n"
                "a,Second brief,https://example.com/v.mp4,ignored\n"
                ",   ,,\n"
                "c,Third brief,,desk\n",
                encoding="utf-8",
            )
            rows = self.runner.read_briefs_csv(
                str(path), brief_column="product brief", reference_column="reference video url", keyword_column="keyword"
            )
            self.assertEqual(len(rows), 3)
            prepared = self.runner.prepare_briefs(rows, max_briefs=2, max_videos=3)
            self.assertEqual([item["brief_id"] for item in prepared["requests"]], ["a", "a-2"])
            self.assertEqual(prepared["requests"][0]["max_charge_usd"], 0.77005)
            self.assertEqual(prepared["requests"][0]["input"]["keyword"], "Nike")
            self.assertEqual(prepared["requests"][1]["input"]["videoUrls"], ["https://example.com/v.mp4"])
            self.assertEqual(prepared["briefs"]["truncated"], 1)
            with self.assertRaises(ValueError):
                self.runner.read_briefs_csv(str(path), brief_column="missing")
            with self.assertRaises(ValueError):
                self.runner.read_briefs_csv(str(pathlib.Path(tmp) / "missing.csv"))
        with self.assertRaises(ValueError):
            self.runner.prepare_briefs([{"product_brief": "x"}], max_briefs=0)
        with self.assertRaises(ValueError):
            self.runner.prepare_briefs([{"product_brief": "x"}], max_videos=51)

    def test_runner_parse_shot_rows(self):
        rows, variants = self.runner.build_shot_rows(
            "folding-desk",
            self.sample_input["productBrief"],
            self.real_rows,
            default_time="2026-12-21T20:38:08.186Z",
        )
        self.assertEqual(rows, self.sample_table)
        self.assertEqual(len(rows), 28)
        self.assertEqual([row["variant_type"] for row in rows[:14]], ["script_skeleton"] * 14)
        self.assertEqual([row["variant_type"] for row in rows[14:]], ["reference_breakdown"] * 14)
        self.assertEqual(variants, self.sample_render)
        self.assertEqual(variants[0]["shots"][0]["visual_direction"], rows[0]["visual"])
        error_rows, error_variants = self.runner.build_shot_rows("b", "brief", {"error": {"message": "HTTP 500"}})
        self.assertEqual(error_rows[0]["variant_type"], "error")
        self.assertEqual(error_rows[0]["error_message"], "HTTP 500")
        self.assertEqual(error_variants, [])
        no_results, _ = self.runner.build_shot_rows("b", "brief", [{"status": "no_results"}])
        self.assertEqual(no_results[0]["variant_type"], "no_results")
        actor_error, _ = self.runner.build_shot_rows(
            "b", "brief", [{"status": "error", "ad_id": "1", "error_code": "bad", "charged": False}]
        )
        self.assertEqual(actor_error[0]["status"], "error")
        self.assertEqual(actor_error[0]["error_message"], "bad")
        self.assertEqual(actor_error[0]["charged"], "false")
        malformed, _ = self.runner.build_shot_rows("b", "brief", [{"status": "ok", "ad_id": "2"}])
        self.assertIn("neither shots nor rewritten_script", malformed[0]["error_message"])

    def test_committed_examples_and_snapshot(self):
        self.assertEqual(self.sample_input["maxVideos"], 1)
        self.assertEqual(self.sample_input["country"], "US")
        self.assertIn("folding", self.sample_input["productBrief"].lower())
        self.assertEqual(len(self.real_rows), 1)
        row = self.real_rows[0]
        self.assertEqual(row["status"], "ok")
        self.assertEqual(len(row["shots"]), 14)
        self.assertEqual(len(row["rewritten_script"]), 14)
        self.assertEqual(row["ad_id"], "965234616610113")
        with (ROOT / "examples" / "sample-shot-table.csv").open(encoding="utf-8", newline="") as handle:
            csv_rows = list(csv.DictReader(handle))
        self.assertEqual(len(csv_rows), 28)
        self.assertEqual(csv_rows[0]["variant_type"], "script_skeleton")
        self.assertEqual(csv_rows[0]["brief_id"], "folding-desk")
        with (ROOT / "examples" / "input-briefs.csv").open(encoding="utf-8", newline="") as handle:
            briefs = list(csv.DictReader(handle))
        self.assertEqual(len(briefs), 1)
        self.assertEqual(briefs[0]["product_brief"], self.sample_input["productBrief"])
        self.assertEqual(self.snapshot["actor_id"], "r6TUxUU4amYjg62aC")
        self.assertEqual(self.snapshot["actor"], "benthepythondev/ad-video-shot-list-api")
        published = {event["event"]: event["price_usd"] for event in self.snapshot["published_pricing"]["events"]}
        self.assertEqual(published, {"ad-shot-list": 0.04, "script-rewrite": 0.02, "extra-video-minute": 0.01})
        self.assertEqual(self.snapshot["published_pricing"]["effective_at"], "2026-12-22T11:50:57Z")
        self.assertEqual(self.snapshot["upcoming_pricing"]["starts_at"], "2026-12-22T11:50:57Z")

    def test_cli_dry_run(self):
        proc = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--dry-run", "--input-csv", "examples/input-briefs.csv"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["requests"][0]["brief_id"], "folding-desk")
        self.assertEqual(payload["requests"][0]["input"], self.sample_input)
        self.assertEqual(payload["max_charge_usd"], 0.59005)
        self.assertEqual(payload["briefs"]["valid"], 1)
        bad = subprocess.run(
            [sys.executable, str(RUNNER_PATH), "--dry-run", "--brief", "x", "--max-videos", "0"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=60,
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("Invalid input", bad.stderr)

    def test_cli_against_mock_apify_endpoint(self):
        requests: list[dict] = []
        responses: list[tuple[int, object]] = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length).decode("utf-8")
                requests.append({
                    "path": self.path,
                    "authorization": self.headers.get("Authorization"),
                    "probe": self.headers.get("X-IE-Probe"),
                    "body": json.loads(raw),
                })
                status, body = responses.pop(0) if responses else (200, [])
                encoded = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        endpoint = f"http://127.0.0.1:{server.server_port}/run"
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out_json = pathlib.Path(tmp) / "shot-table.json"
                out_csv = pathlib.Path(tmp) / "shot-table.csv"
                gh_out = pathlib.Path(tmp) / "gh.txt"
                responses.append((200, self.real_rows))
                code = self.runner.main([
                    "--token", "test-token",
                    "--input-csv", "examples/input-briefs.csv",
                    "--endpoint", endpoint,
                    "--output", str(out_json),
                    "--csv", str(out_csv),
                    "--github-output", str(gh_out),
                    "--probe",
                ])
                self.assertEqual(code, 0)
                self.assertEqual(len(requests), 1)
                req = requests[0]
                self.assertIn("timeout=300&memory=512&format=json&clean=true", req["path"])
                self.assertIn("maxTotalChargeUsd=0.59005", req["path"])
                self.assertEqual(req["authorization"], "Bearer test-token")
                self.assertEqual(req["probe"], "1")
                self.assertEqual(req["body"], self.sample_input)
                self.assertEqual(json.loads(out_json.read_text(encoding="utf-8")), self.sample_table)
                with out_csv.open(encoding="utf-8", newline="") as handle:
                    rows = list(csv.DictReader(handle))
                self.assertEqual(len(rows), 28)
                self.assertEqual(rows[0]["variant_type"], "script_skeleton")
                github_text = gh_out.read_text(encoding="utf-8")
                self.assertIn("count=28", github_text)
                self.assertIn("variants=1", github_text)
                self.assertIn("script_shots=14", github_text)
                self.assertIn("errors=0", github_text)

                responses.append((500, {"error": "boom"}))
                fail_json = pathlib.Path(tmp) / "fail.json"
                code_500 = self.runner.main([
                    "--token", "test-token", "--brief", "A desk", "--keyword", "desk",
                    "--endpoint", endpoint, "--output", str(fail_json),
                ])
                self.assertEqual(code_500, 1)
                failed = json.loads(fail_json.read_text(encoding="utf-8"))
                self.assertEqual(failed[0]["variant_type"], "error")
                self.assertIn("HTTP 500", failed[0]["error_message"])

                responses.append((200, []))
                empty_json = pathlib.Path(tmp) / "empty.json"
                code_empty = self.runner.main([
                    "--token", "test-token", "--brief", "A desk", "--keyword", "desk",
                    "--endpoint", endpoint, "--output", str(empty_json),
                ])
                self.assertEqual(code_empty, 1)
                empty_rows = json.loads(empty_json.read_text(encoding="utf-8"))
                self.assertEqual(empty_rows[0]["error_message"], "Actor returned no rows")
        finally:
            server.shutdown()
            server.server_close()

    def test_action_and_docs(self):
        action = (ROOT / "action.yml").read_text(encoding="utf-8")
        for token in (
            "apify_token", "input_csv", "brief_column", "max_videos", "output_path", "csv_path",
            "scripts/run_shot_list.py", "github.action_path", "outputs:", "count", "variants",
        ):
            self.assertIn(token, action)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertTrue(readme.startswith("# Generate ad-video shot lists and script skeletons from a product brief\n"))
        for token in (
            ACTOR_URL, TOOL_URL, "Import from File", "Authorization: Bearer YOUR_APIFY_TOKEN",
            "REPLACE_GOOGLE_SHEET_ID", "Shot Table", "script_skeleton", "reference_breakdown",
            "Optional render webhook", "FAQ", "How much does one product brief cost?",
        ):
            self.assertIn(token, readme)
        for rel in ("docs/listing-research.md", "docs/launch-plan.md", "llms.txt", "LICENSE"):
            self.assertTrue((ROOT / rel).is_file(), rel)
        self.assertIn("# Listing research:", (ROOT / "docs" / "listing-research.md").read_text(encoding="utf-8"))
        self.assertIn("## Measure", (ROOT / "docs" / "launch-plan.md").read_text(encoding="utf-8"))
        self.assertIn(ACTOR_URL, (ROOT / "llms.txt").read_text(encoding="utf-8"))

    def test_prohibited_scan_and_prose_hygiene(self):
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            if "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo"):
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for bad in PROHIBITED:
                self.assertNotIn(bad, text.lower(), f"{bad!r} in {path.relative_to(ROOT)}")
            if path.suffix != ".json":
                self.assertNotIn("\u2014", text, f"em dash in {path.relative_to(ROOT)}")
                self.assertNotIn("\u2013", text, f"en dash in {path.relative_to(ROOT)}")
        linked = re.findall(r"https?://[^\s)\]>`\"']+", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertFalse([url for url in linked if "github.io" in url])


if __name__ == "__main__":
    unittest.main()
