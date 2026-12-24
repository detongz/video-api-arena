#!/usr/bin/env python3
import ast
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SYNC_SCRIPT = REPO_ROOT / "scripts" / "sync_models.py"
FIXTURE_PATH = REPO_ROOT / "tests" / "fixtures" / "pricing_20261225_sample.json"
HTML_PATH = REPO_ROOT / "index.html"
README_PATH = REPO_ROOT / "README.md"
DATA_PATH = REPO_ROOT / "data" / "video-models.json"

EXPECTED_SPOTLIGHT = [
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
    "gemini-nano-banana-3",
    "deepseek-v4.1-flash-1017-sg",
]

MOCK_KEY = "sk-mock-test-key-98765"


def load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_models", str(SYNC_SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeResponse(object):
    def __init__(self, payload, headers=None, status=200):
        self._payload = payload
        self.headers = headers or {}
        self.status = status

    def read(self):
        return json.dumps(self._payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class MockNetwork(object):
    def __init__(self, usage_mode="normal"):
        self.calls = []
        self.poll_counts = {}
        self.usage_mode = usage_mode

    def __call__(self, req, timeout=None, **kwargs):
        url = req.full_url
        method = req.get_method()
        body = None
        if getattr(req, "data", None):
            body = json.loads(req.data.decode("utf-8"))
        self.calls.append((method, url, body))

        assert "api.hop-base.com" in url, "Unexpected host in mock call: " + url

        if url.endswith("/v1/models"):
            assert method == "GET", "Model discovery must be GET only"
            return FakeResponse(
                {
                    "object": "list",
                    "data": [
                        {"id": "kling-v4-5-preview"},
                        {"id": "deepseek-v4.1-flash-1017-sg"},
                        {"id": "claude-sonnet-5-6"},
                    ],
                }
            )

        if url.endswith("/v1/video/generate") and method == "POST":
            mid = body["model"]
            if "seedance" in mid:
                return FakeResponse({"task": {"id": "task_seed_1"}})
            return FakeResponse({"id": "task_gen_1", "task": {"id": "task_gen_1"}})

        if url.endswith("/api/v1/services/aigc/video-generation/video-synthesis") and method == "POST":
            return FakeResponse({"output": {"task_id": "task_wan_1", "task_status": "PENDING"}})

        if method == "GET" and "/v1/video/tasks/" in url:
            n = self.poll_counts.get(url, 0) + 1
            self.poll_counts[url] = n
            assert n <= 5, "Polling loop did not terminate within mock budget"
            if n < 2:
                return FakeResponse({"status": "processing"})
            usage = None if self.usage_mode == "none" else {"cost_usd": 0.12345678, "cost": 0.84, "currency": "CNY"}
            return FakeResponse(
                {
                    "status": "completed",
                    "outputs": ["https://cdn.example.com/video.mp4"],
                    "usage": usage,
                }
            )

        if method == "GET" and "/api/v1/tasks/" in url:
            n = self.poll_counts.get(url, 0) + 1
            self.poll_counts[url] = n
            assert n <= 5, "Wan polling loop did not terminate within mock budget"
            if n < 2:
                return FakeResponse({"output": {"task_status": "RUNNING"}})
            usage = None if self.usage_mode == "none" else {"cost_usd": 0.12345678, "cost": 0.84, "currency": "CNY"}
            return FakeResponse(
                {
                    "output": {"task_status": "SUCCEEDED", "video_url": "https://cdn.example.com/wan.mp4"},
                    "usage": usage,
                }
            )

        if url.endswith("/v1/images/generations") and method == "POST":
            mid = body["model"]
            if mid.startswith("gpt-image-"):
                assert "response_format" not in body, "GPT Image payload must omit response_format"
                assert body["size"] != "1K", "GPT Image 2.6 rejects 1K shorthand"
            return FakeResponse(
                {
                    "created": 1766600000,
                    "data": [{"b64_json": "aGVsbG8="}],
                    "usage": {
                        "input_tokens": 10,
                        "output_tokens": 200,
                        "total_tokens": 210,
                        "cost_usd": 0.01234567,
                        "cost": 0.084,
                        "currency": "CNY",
                    },
                }
            )

        if url.endswith("/v1/chat/completions") and method == "POST":
            assert body.get("stream") is False, "Snippet must use non-streaming for cost_usd check"
            assert body["model"] == "deepseek-v4.1-flash-1017-sg"
            return FakeResponse(
                {
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}}],
                    "usage": {"prompt_tokens": 5, "completion_tokens": 2, "cost_usd": 0.00012345, "cost": 0.00084, "currency": "CNY"},
                },
                headers={"X-HopBase-Cost-USD": "0.00012345", "X-HopBase-Cost": "0.00084"},
            )

        raise AssertionError("Unexpected request in network-disabled mock: {} {}".format(method, url))


def forbid_network(*args, **kwargs):
    raise AssertionError("Real socket network access is forbidden during mock tests")


def exec_mocked(code, mock_net):
    ast.parse(code)
    buf = io.StringIO()
    env_patch = mock.patch.dict(os.environ, {"HOPBASE_API_KEY": MOCK_KEY, "ANTHROPIC_AUTH_TOKEN": MOCK_KEY}, clear=False)
    with env_patch:
        with mock.patch.object(urllib.request, "urlopen", mock_net), \
             mock.patch.object(socket, "socket", forbid_network), \
             mock.patch.object(socket, "create_connection", forbid_network), \
             mock.patch.object(time, "sleep", lambda _s: None), \
             contextlib.redirect_stdout(buf):
            exec(compile(ast.parse(code), "<snippet>", "exec"), {"__name__": "__main__"})
    out = buf.getvalue()
    assert MOCK_KEY not in out, "Mock API key leaked in snippet stdout: " + out
    return out


def extract_md_python_blocks(text):
    return re.findall(r"```python\s*\n([\s\S]*?)```", text)


class SyncModelsTests(unittest.TestCase):
    def test_script_ast_and_offline_normalize(self):
        src = SYNC_SCRIPT.read_text(encoding="utf-8")
        ast.parse(src)
        mod = load_sync_module()
        raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        cat = mod.normalize_video_catalog(raw)
        self.assertEqual(cat["model_count"], 39)
        self.assertEqual(len(cat["models"]), 39)
        ids = [m["id"] for m in cat["models"]]
        self.assertIn("kling-v4-5-preview", ids)
        self.assertNotIn("gpt-5.5", ids)
        self.assertNotIn("claude-sonnet-5-6", ids)

        k45 = [m for m in cat["models"] if m["id"] == "kling-v4-5-preview"][0]
        self.assertEqual(k45["supported_resolutions"], ["480p", "1080p"])
        self.assertEqual((k45["duration_min"], k45["duration_max"]), (3, 45))
        self.assertTrue(k45["text_to_video_ready"])
        self.assertAlmostEqual(k45["rates"]["480p_silent_noref"], 0.05882352941176471)
        self.assertAlmostEqual(k45["rates"]["1080p_silent_noref"], 0.22058823529411764)

        rel_ids = [m["id"] for m in cat["related_models"]]
        self.assertEqual(rel_ids, EXPECTED_SPOTLIGHT)
        unavail_labels = [u["label"] for u in cat["unavailable_models"]]
        self.assertEqual(unavail_labels, ["Seedance 2.6", "Google Veo"])
        import datetime
        expected_today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")
        self.assertEqual(cat["fetched_at"][:10], expected_today)
        self.assertEqual(cat["gateway_facts"]["claude_code_base_url"], "https://api.hop-base.com")
        self.assertTrue(cat["gateway_facts"]["claude_code_no_v1"])

        for rel in cat["related_models"]:
            self.assertIsNotNone(rel["input"])
            self.assertIsNotNone(rel["output"])
        ds = [r for r in cat["related_models"] if r["id"] == "deepseek-v4.1-flash-1017-sg"][0]
        self.assertAlmostEqual(ds["off_peak"]["input"], ds["input"] * 0.5)
        nb = [r for r in cat["related_models"] if r["id"] == "gemini-nano-banana-3"][0]
        self.assertAlmostEqual(nb["image_tiers"]["1k"], 0.0336)
        self.assertIn("8k", nb["image_tiers"])

    def test_availability_notes_update_if_models_appear(self):
        mod = load_sync_module()
        raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        raw["data"].append(
            {
                "platform": "seedance",
                "models": [
                    {"id": "seedance-2-6-future-test", "name": "Seedance 2.6 Test", "category": "video", "price_unit": "second", "video_tokens": {"720p": 0.1}},
                    {"id": "veo-future-test", "name": "Veo Test", "category": "video", "price_unit": "second", "video_tokens": {"720p": 0.1}},
                ],
            }
        )
        cat = mod.normalize_video_catalog(raw)
        self.assertEqual(cat["unavailable_models"], [])

    def test_cli_from_file_and_html_markers(self):
        mod = load_sync_module()
        raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        tmpdir = tempfile.mkdtemp(prefix=".test-tmp-", dir=str(REPO_ROOT))
        try:
            out_json = pathlib.Path(tmpdir) / "video-models.json"
            out_html = pathlib.Path(tmpdir) / "index.html"
            shutil.copyfile(str(HTML_PATH), str(out_html))
            proc = subprocess.run(
                [sys.executable, str(SYNC_SCRIPT), "--from-file", str(FIXTURE_PATH), "--out", str(out_json), "--html", str(out_html), "--update-html"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            data = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(data["model_count"], 39)
            # Fixture intentionally omits non-target non-spotlight video models? All 39 video models are in fixture:
            self.assertEqual(len(data["models"]), 39)
        finally:
            shutil.rmtree(tmpdir)
        _ = mod


class StaticHtmlAndLinkTests(unittest.TestCase):
    def test_static_html_matches_json(self):
        html = HTML_PATH.read_text(encoding="utf-8")
        data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        m = re.search(r'<script id="video-models-data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)
        embedded = json.loads(m.group(1))
        self.assertEqual(embedded, data)
        self.assertEqual(data["model_count"], 39)

        main_tbody = re.search(r'<tbody id="static-catalog-tbody">([\s\S]*?)</tbody>', html).group(1)
        self.assertEqual(len(re.findall(r'data-model-id="', main_tbody)), 39)
        self.assertIn('data-model-id="kling-v4-5-preview"', main_tbody)

        spot_tbody = re.search(r'<tbody id="spotlight-tbody">([\s\S]*?)</tbody>', html).group(1)
        self.assertEqual(len(re.findall(r'data-spotlight-id="', spot_tbody)), 4)
        for mid in EXPECTED_SPOTLIGHT:
            self.assertIn('data-spotlight-id="{}"'.format(mid), spot_tbody)

        dates = set(re.findall(r"<!-- SYNC:DATE_START -->(.*?)<!-- SYNC:DATE_END -->", html))
        self.assertEqual(dates, {"2026-12-25"})
        counts = set(re.findall(r"<!-- SYNC:COUNT_START -->(.*?)<!-- SYNC:COUNT_END -->", html))
        self.assertEqual(counts, {"39"})
        self.assertIn("Seedance 2.6 — NOT available on HopBase right now:", html)

    def test_links_disclosure_and_identity_literals(self):
        bad_home_inv = "hop-base.com" + "/?inv="
        bad_dbl_login = "/" + "/login"
        bad_login_user = "misha" + "netizen"
        allowed_inv_prefix = "https://api.hop-base.com/login?inv=d8cb8ays&utm_source=github&utm_medium=tool&utm_campaign="

        exts = {".md", ".html", ".py", ".json", ".js", ".svg"}
        for p in REPO_ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or "__pycache__" in p.parts:
                continue
            if p.suffix not in exts and p.name != "LICENSE":
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            rel = str(p.relative_to(REPO_ROOT))
            self.assertEqual(text.count(bad_home_inv), 0, "Forbidden homepage inv link in " + rel)
            self.assertEqual(text.count(bad_dbl_login), 0, "Forbidden double-slash login in " + rel)
            self.assertEqual(text.count(bad_login_user), 0, "Forbidden login name literal in " + rel)
            for url in re.findall(r"https://[^\s\"'<>)]*inv=[^\s\"'<>)]*", text):
                self.assertTrue(url.startswith(allowed_inv_prefix), "Referral URL missing required UTM template in {}: {}".format(rel, url))

        for rel in ["index.html", "README.md"]:
            t = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("$10 (~$10.67 w/ card fee)", t)
            self.assertIn("referral commission", t)
            self.assertIn("usage.cost_usd", t)
            self.assertIn("Seedance 2.6", t)
            self.assertIn("Veo", t)
            self.assertIn('ANTHROPIC_BASE_URL="https://api.hop-base.com"', t)
            self.assertNotIn('ANTHROPIC_BASE_URL="https://api.hop-base.com/v1"', t)


class SnippetCompileAndMockExecutionTests(unittest.TestCase):
    def run_node(self, args):
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin, "node is required for frontend mock tests in this environment")
        proc = subprocess.run([node_bin] + args, cwd=str(REPO_ROOT), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        return proc.stdout

    def test_frontend_js_suite(self):
        out = self.run_node(["tests/test_frontend.js"])
        self.assertIn("PASS test_frontend.js", out)

    def test_all_generated_python_snippets_ast_and_mock_exec(self):
        tmpdir = tempfile.mkdtemp(prefix=".snip-tmp-", dir=str(REPO_ROOT))
        try:
            dump_path = pathlib.Path(tmpdir) / "snippets.json"
            self.run_node(["tests/test_frontend.js", "--dump-snippets", str(dump_path)])
            items = json.loads(dump_path.read_text(encoding="utf-8"))
            self.assertEqual(len(items), 39 * 3 + 4)
            seen_kinds = set()
            for item in items:
                code = item["code"]
                self.assertIsNotNone(ast.parse(code))
                net = MockNetwork("normal")
                out = exec_mocked(code, net)
                self.assertIn("usage.cost_usd", out)
                if item["kind"] == "video":
                    posts = [c for c in net.calls if c[0] == "POST"]
                    self.assertEqual(len(posts), 1, "Video runner must submit exactly once (anti-double-billing)")
                    self.assertTrue(posts[0][1].endswith(item["submit_endpoint"]))
                    if item["protocol"] == "bailian_wan":
                        self.assertIn("/api/v1/services/aigc/", posts[0][1])
                    self.assertIn("0.12345678", out)
                    self.assertIn("0.84", out)
                    self.assertIn(item["payload"]["model"], posts[0][2]["model"])
                    seen_kinds.add(("video", item["protocol"]))
                elif item["protocol"] == "deepseek_chat":
                    self.assertIn("0.00012345", out)
                    self.assertIn("ok", out)
                else:
                    self.assertIn("0.01234567", out)
                    self.assertIn("Images returned: 1", out)
                    seen_kinds.add(("spotlight", item["protocol"]))

            # Null-usage edge case on terminal response must not crash
            for proto in ("kling", "seedance", "bailian_wan", "minimax"):
                sample = next(x for x in items if x["kind"] == "video" and x["protocol"] == proto)
                out_null = exec_mocked(sample["code"], MockNetwork("none"))
                self.assertIn("None", out_null)
        finally:
            shutil.rmtree(tmpdir)

    def test_static_and_readme_python_snippets_ast_and_mock_exec(self):
        html = HTML_PATH.read_text(encoding="utf-8")
        m = re.search(r'<pre><code id="preflightPySnippet">([\s\S]*?)</code></pre>', html)
        self.assertIsNotNone(m)
        preflight_code = m.group(1)
        net = MockNetwork("normal")
        out = exec_mocked(preflight_code, net)
        self.assertIn("$0", out)
        self.assertIn("usage.cost_usd", out)
        self.assertEqual(len(net.calls), 1)
        self.assertEqual(net.calls[0][0], "GET")

        readme_blocks = extract_md_python_blocks(README_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(readme_blocks), 1)
        for code in readme_blocks:
            ast.parse(code)
            net2 = MockNetwork("normal")
            out2 = exec_mocked(code, net2)
            self.assertIn("$0", out2)
            self.assertEqual(net2.calls[0][0], "GET")
            self.assertTrue(net2.calls[0][1].endswith("/v1/models"))


if __name__ == "__main__":
    unittest.main()
