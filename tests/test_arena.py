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
            if self.usage_mode == "stuck":
                return FakeResponse({"task": {"id": "task_seed_1", "status": "processing"}})
            assert n <= 5, "Polling loop did not terminate within mock budget"
            is_seed = "task_seed_1" in url
            if n < 2:
                return FakeResponse({"task": {"id": "task_seed_1", "status": "processing"}} if is_seed else {"status": "processing"})
            usage = None if self.usage_mode == "none" else {"cost_usd": 0.12345678, "cost": 0.84, "currency": "CNY"}
            if is_seed:
                return FakeResponse(
                    {
                        "task": {
                            "id": "task_seed_1",
                            "status": "completed",
                            "outputs": ["https://cdn.example.com/seedance.mp4"],
                        },
                        "usage": usage,
                    }
                )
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


def exec_mocked(code, mock_net, args=()):
    ast.parse(code)
    buf = io.StringIO()
    env_patch = mock.patch.dict(os.environ, {"HOPBASE_API_KEY": MOCK_KEY, "ANTHROPIC_AUTH_TOKEN": MOCK_KEY}, clear=False)
    with env_patch, mock.patch.object(sys, "argv", ["clip.py"] + list(args)):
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
        allowed_inv_prefix = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github_pages&utm_medium=tool&utm_campaign="
        allowed_backup_inv = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays"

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
                cleaned = url.rstrip(",.;:)")
                self.assertTrue(
                    cleaned.startswith(allowed_inv_prefix) or cleaned == allowed_backup_inv
                    or (rel in ("README.md", "tests/test_arena.py") and cleaned == CtaReferralLinkTests.README_CTA),
                    "Referral URL missing required UTM template or exact backup link in {}: {}".format(rel, url),
                )

        for rel in ["index.html", "README.md"]:
            t = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("Record $0.40 once", t)
            self.assertIn("3c49967", t)
            self.assertIn("36/36 offline checks passed", t)
            self.assertIn("referral commission", t)
            self.assertIn("usage.cost_usd", t)
            self.assertIn("Seedance 2.6", t)
            self.assertIn("Veo", t)
            self.assertIn('ANTHROPIC_BASE_URL="https://api.hop-base.com"', t)
            self.assertNotIn('ANTHROPIC_BASE_URL="https://api.hop-base.com/v1"', t)

    def test_first_payment_path(self):
        for rel in ("index.html", "README.md", "llms.txt"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("$10.67", text, rel)
            self.assertNotIn("minimum top-up $10", text.lower(), rel)
            self.assertIn("https://hop-base.com/blog/ai-api-payment-methods-alipay-wechat-card", text, rel)
            self.assertIn("https://detongz.github.io/hopbase-api-skill/#check-402", text, rel)
            self.assertIn("#model-access-check", text, rel)
        html = HTML_PATH.read_text(encoding="utf-8")
        self.assertEqual(html.count('id="model-access-check"'), 1)
        self.assertIn('href="#resume-video"', html.split('id="prePaymentPath"', 1)[1].split('</ol>', 1)[0])

    def test_seo_geo_files_and_jsonld_valid(self):
        import xml.etree.ElementTree as ET
        from urllib.parse import parse_qs, urlsplit

        site = "https://detongz.github.io/video-api-arena/"
        robots = (REPO_ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: " + site + "sitemap.xml", robots)
        groups, disallows, cur_uas = {}, {}, []
        for raw in robots.splitlines() + [""]:
            line = raw.strip()
            if not line:
                cur_uas = []
                continue
            key, _, val = line.partition(":")
            key, val = key.strip().lower(), val.strip()
            if key == "user-agent":
                cur_uas.append(val)
                groups.setdefault(val, set())
                disallows.setdefault(val, set())
            elif key == "allow":
                for ua in cur_uas:
                    groups.setdefault(ua, set()).add(val)
            elif key == "disallow":
                for ua in cur_uas:
                    disallows.setdefault(ua, set()).add(val)
        for bot in ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot"):
            self.assertIn("/", groups.get(bot, set()), bot + " must be explicitly allowed")
            self.assertNotIn("/", disallows.get(bot, set()), bot + " must not be disallowed")

        root = ET.fromstring((REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        entries = root.findall("sm:url", ns)
        locs = [u.find("sm:loc", ns).text for u in entries]
        self.assertEqual(locs, [site])
        for u in entries:
            self.assertEqual(u.find("sm:lastmod", ns).text, "2026-12-25")

        llms = (REPO_ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(site, llms)
        self.assertIn("Seedance 2.6", llms)
        self.assertIn("Veo", llms)
        self.assertIn("$0.0336", llms)
        self.assertIn("UTC+8", llms)
        self.assertIn("Opus 5.6", llms)
        expected_cta = "https://api.hop-base.com/login" + "?tab=register&inv=d8cb8ays&utm_source=llms_txt"
        self.assertIn("?tab=register&inv=d8cb8ays&utm_source=llms_txt", llms)
        self.assertIn(expected_cta, llms)
        self.assertIn("clean link without referral code", llms.lower())
        self.assertEqual(llms.count("/" + "/login"), 0)
        self.assertEqual(llms.count("hop-base.com" + "/?inv="), 0)
        self.assertEqual(llms.lower().count("re" + "charge"), 0)
        bare_logins = re.findall(r"https://api\.hop-base\.com/login(?![?/\w])", llms)
        self.assertEqual(bare_logins, ["https://api.hop-base.com/login"])
        for u in re.findall(r"https://api\.hop-base\.com/login[^\s)\"']*", llms):
            parsed = urlsplit(u.rstrip(";,.("))
            self.assertEqual(parsed.scheme + "://" + parsed.netloc + parsed.path, "https://api.hop-base.com/login")
            if parsed.query:
                qs = parse_qs(parsed.query)
                self.assertEqual(qs.get("tab"), ["register"])
                self.assertEqual(qs.get("inv"), ["d8cb8ays"])
                if "utm_source" in qs:
                    self.assertEqual(qs.get("utm_source"), ["llms_txt"])
                    self.assertEqual(qs.get("utm_medium"), ["reference"])
                    self.assertEqual(qs.get("utm_campaign"), ["video_api_arena"])

        html_text = HTML_PATH.read_text(encoding="utf-8")
        head = html_text.split("<head>", 1)[1].split("</head>", 1)[0]
        self.assertIn('<link rel="canonical" href="' + site + '">', head)
        for pat in (
            r'<meta name="description" content="([^"]+)">',
            r'<meta property="og:title" content="([^"]+)">',
            r'<meta property="og:description" content="([^"]+)">',
        ):
            m = re.search(pat, head)
            self.assertIsNotNone(m, pat)
            self.assertTrue(m.group(1).strip())
        webapps = []
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_text, flags=re.S):
            obj = json.loads(blob)
            if obj.get("@type") == "WebApplication":
                webapps.append(obj)
        self.assertEqual(len(webapps), 1)
        self.assertEqual(webapps[0]["url"], site)
        self.assertTrue(webapps[0]["name"])
        self.assertTrue(webapps[0]["description"])

    def test_real_integration_proofs_section(self):
        html = HTML_PATH.read_text(encoding="utf-8")
        self.assertIn('<section class="panel" id="proofs" aria-label="3 Real Integration Proofs">', html)
        for marker in ('id="proofAntiDoubleBilling"', 'id="proofGptImageMigration"', 'id="proofHkSgClaudeDeepseek"'):
            self.assertIn(marker, html)
        self.assertIn("https://github.com/detongz/seedance-2-5-safe-polling", html)
        self.assertIn("36/36 offline checks passed", html)
        self.assertIn("Seedance 2.5 / Kling 4.5", html)
        self.assertIn("GPT Image 1.5 → 2.6", html)
        self.assertIn(">40s fake HTTP 200", html)
        self.assertIn("Claude Code + DeepSeek V4.1 SG", html)
        self.assertIn("$0 GET /v1/models", html)
        self.assertIn('id="copySafePollVerifyBtn"', html)
        self.assertIn('id="copyGptImage26Btn"', html)
        self.assertIn('id="copyClaudeDsSgBtn"', html)
        self.assertEqual(html.count("recharge"), 0)
        for card_id in ("proofAntiDoubleBilling", "proofGptImageMigration", "proofHkSgClaudeDeepseek"):
            seg = html.split('id="%s"' % card_id, 1)[1].split("</article>", 1)[0]
            for label in ("真痛点", "源码", "可核账单"):
                self.assertIn(label, seg, "%s missing %s" % (card_id, label))
            self.assertIn("usage.cost_usd", seg)


class CtaReferralLinkTests(unittest.TestCase):
    README_CTA = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=video_api_arena"
    CANONICAL = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github_pages&utm_medium=tool&utm_campaign=video_api_arena"

    def _parse_anchors(self, html_text):
        from html.parser import HTMLParser

        class AnchorParser(HTMLParser):
            def __init__(self):
                super().__init__(convert_charrefs=True)
                self.items = []
                self._cur = None

            def handle_starttag(self, tag, attrs):
                if tag.lower() == "a":
                    self._cur = [dict(attrs), ""]

            def handle_data(self, data):
                if self._cur is not None:
                    self._cur[1] += data

            def handle_endtag(self, tag):
                if tag.lower() == "a" and self._cur is not None:
                    self.items.append((self._cur[0], self._cur[1].strip()))
                    self._cur = None

        p = AnchorParser()
        p.feed(html_text)
        return p.items

    def test_zero_forbidden_patterns_and_no_recharge_links(self):
        bad_home_inv = "hop-base.com" + "/?inv="
        bad_dbl_login = "/" + "/login"
        for ext in ("*.html", "*.js", "*.md"):
            for p in REPO_ROOT.rglob(ext):
                if ".git" in p.parts or "__pycache__" in p.parts:
                    continue
                t = p.read_text(encoding="utf-8")
                rel = str(p.relative_to(REPO_ROOT))
                self.assertEqual(t.count(bad_home_inv), 0, rel)
                self.assertEqual(t.count(bad_dbl_login), 0, rel)
        for rel in ("index.html", "README.md"):
            t = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("/plugins/payment", t, rel)
            self.assertNotIn("payment-epay/recharge", t, rel)
            for attrs, _ in self._parse_anchors(t):
                href = attrs.get("href", "")
                self.assertNotIn("recharge", href.lower(), "Recharge link in " + rel + ": " + href)

    def test_ep0_nanobanana_and_tool_entry_companion_cards(self):
        html = HTML_PATH.read_text(encoding="utf-8")
        proofs = html.split('<section class="panel" id="proofs" aria-label="3 Real Integration Proofs">', 1)[1].split("</section>", 1)[0]
        new_block = proofs.split('id="proofEp0ClaudeOpus56"', 1)[1]
        new_block = 'id="proofEp0ClaudeOpus56"' + new_block

        for card_id in ("proofEp0ClaudeOpus56", "proofNanoBanana3Pitfalls", "proofSafePollingToolkitEntry"):
            self.assertIn('id="%s"' % card_id, proofs)
            seg = proofs.split('id="%s"' % card_id, 1)[1].split("</article>", 1)[0]
            for label in ("真痛点", "源码", "可核账单", "usage.cost_usd"):
                self.assertIn(label, seg, "%s missing %s" % (card_id, label))

        for needle in (
            "EP0", "Claude Opus 5.6", "claude-opus-5-6", "ccmax", "ANTHROPIC_BASE_URL", "budget_tokens",
            'ANTHROPIC_BASE_URL="https://api.hop-base.com"', "output_config", "$4", "$20",
            "Nano Banana 3 4 坑速查", "gemini-nano-banana-3", "mask", 'background: "transparent"',
            "stream: true", "$0.0336", "$0.0504", "$0.1134", "all-or-nothing",
            "https://github.com/detongz/seedance-2-5-safe-polling", "36/36 offline checks passed", "3c49967",
            "--single-writer-recovery",
            "EP0–EP5 实测入口",
            "https://detongz.github.io/video-api-cost-calculator/#nano-banana-3-batch",
            "https://detongz.github.io/video-api-cost-calculator/#deepseek-peak-clock",
            "On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.",
            "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github_pages&utm_medium=tool&utm_campaign=video_api_arena",
        ):
            self.assertIn(needle, new_block, "companion block missing " + needle)

        self.assertNotIn('ANTHROPIC_BASE_URL="https://api.hop-base.com/v1"', html)
        for bad in ("recharge", "hop-base.com" + "/?inv=", "payment-epay", "/" + "/login"):
            self.assertNotIn(bad, new_block)

        m_opus = re.search(r'<pre><code id="opus56SafeSnippet">([\s\S]*?)</code></pre>', html)
        self.assertIsNotNone(m_opus)
        self.assertNotIn("budget_tokens", m_opus.group(1))
        self.assertIn('"model":"claude-opus-5-6"', m_opus.group(1))

        m_nb = re.search(r'<pre><code id="banana3PitfallsSnippet">([\s\S]*?)</code></pre>', html)
        self.assertIsNotNone(m_nb)
        for bad_field in ('"mask"', '"stream"', '"background"'):
            self.assertNotIn(bad_field, m_nb.group(1))

        canonical = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github_pages&utm_medium=tool&utm_campaign=video_api_arena"
        for tag in re.findall(r"<a\b[^>]*>", new_block):
            if "api.hop-base.com/login" in tag:
                self.assertIn('href="%s"' % canonical, tag)
                self.assertIn("sponsored", tag)
                self.assertIn("noopener", tag)
                self.assertIn('data-cta="referral"', tag)
            if 'class="btn' in tag and "href=\"http" in tag:
                self.assertIn("inv=d8cb8ays", tag)
                self.assertIn("tab=register", tag)

        readme = README_PATH.read_text(encoding="utf-8")
        for needle in (
            "EP0–EP5 实测入口", "ccmax", "budget_tokens", "Nano Banana 3 4 坑速查",
            "36/36 offline checks passed", "3c49967",
            "https://detongz.github.io/video-api-cost-calculator/#nano-banana-3-batch",
            "https://detongz.github.io/video-api-cost-calculator/#deepseek-peak-clock",
            self.README_CTA,
        ):
            self.assertIn(needle, readme)

    def test_main_ctas_all_carry_inv_and_exactly_one_clean_link(self):
        import urllib.parse

        html = HTML_PATH.read_text(encoding="utf-8")
        anchors = self._parse_anchors(html)

        clean_links = []
        referral_links = []
        marked_ctas = []
        for attrs, text in anchors:
            href = attrs.get("href", "")
            cls = (attrs.get("class") or "").split()
            rel = (attrs.get("rel") or "").split()
            parsed = urllib.parse.urlparse(href)
            if parsed.hostname == "api.hop-base.com" and parsed.path == "/login":
                if not parsed.query:
                    clean_links.append((attrs, text))
                    self.assertEqual(attrs.get("href"), "https://api.hop-base.com/login")
                    self.assertEqual(text, "Clean link without referral code")
                    self.assertEqual(attrs.get("data-clean-link"), "1")
                    self.assertNotIn("sponsored", rel)
                    self.assertNotIn("btn", cls)
                    continue
                qs = urllib.parse.parse_qs(parsed.query)
                referral_links.append((attrs, text))
                self.assertEqual(qs.get("inv"), ["d8cb8ays"], href)
                self.assertEqual(qs.get("tab"), ["register"], href)
                self.assertIn("sponsored", rel)
                self.assertIn("noopener", rel)
                if attrs.get("data-backup-link") == "1":
                    self.assertEqual(href, "https://api.hop-base.com/login?tab=register&inv=d8cb8ays", href)
                else:
                    self.assertEqual(qs.get("utm_source"), ["github_pages"], href)
                    self.assertEqual(qs.get("utm_medium"), ["tool"], href)
                    self.assertEqual(qs.get("utm_campaign"), ["video_api_arena"], href)
                    self.assertEqual(href, self.CANONICAL, href)
                if attrs.get("data-cta") == "referral":
                    marked_ctas.append(attrs)

        self.assertEqual(len(clean_links), 1, "Expected exactly 1 clean disclosure link")
        self.assertGreaterEqual(len(marked_ctas), 2, "Expected top and main CTA buttons marked with data-cta")
        self.assertGreaterEqual(len(referral_links), 3, "Top nav, hero button and footer referral links expected")

        for attrs, _ in anchors:
            cls = (attrs.get("class") or "").split()
            href = attrs.get("href", "")
            if "btn" in cls and href.startswith("http"):
                self.assertIn("inv=d8cb8ays", href, "External .btn link missing inv: " + href)
                self.assertIn("tab=register", href, "External .btn link missing tab=register: " + href)

        self.assertEqual(html.count('href="https://api.hop-base.com/login"'), 1)
        self.assertIn('data-cta="referral"', html)
        self.assertIn("first_touch", html)
        self.assertIn("On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", html)
        self.assertIn("resolveFirstTouch", html)
        self.assertIn("updateCtaLinks", html)

    def test_readme_ctas_canonical_and_no_bare_login(self):
        import urllib.parse

        readme = README_PATH.read_text(encoding="utf-8")
        self.assertGreaterEqual(readme.count(self.README_CTA), 2)
        self.assertNotIn('href="https://api.hop-base.com/login"', readme)
        bare_login_urls = re.findall(r"https://api\.hop-base\.com/login(?![\w?&])", readme)
        self.assertEqual(bare_login_urls, [], "README must not contain bare /login URLs")
        self.assertIn("On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next.", readme)
        backup_url = "https://api.hop-base.com/login?tab=register&inv=d8cb8ays"
        for url in re.findall(r"https://[^\s\"'<>)]*inv=[^\s\"'<>)]*", readme):
            cleaned = url.rstrip(",.;:)")
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(cleaned).query)
            self.assertEqual(qs.get("inv"), ["d8cb8ays"], cleaned)
            self.assertEqual(qs.get("tab"), ["register"], cleaned)
            self.assertIn(cleaned, (self.README_CTA, backup_url), cleaned)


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
                out = exec_mocked(code, net, ["--submit"] if item["kind"] == "video" else [])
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

            # Null-usage edge case on terminal response must report pending without crashing
            for proto in ("kling", "seedance", "bailian_wan", "minimax"):
                sample = next(x for x in items if x["kind"] == "video" and x["protocol"] == proto)
                out_null = exec_mocked(sample["code"], MockNetwork("none"), ["--submit"])
                self.assertIn("pending", out_null.lower())
                self.assertIn("None", out_null)

            # Seedance nested task.outputs and bounded MAX_POLLS termination (no infinite loop, 1 POST only)
            sd_sample = next(x for x in items if x["kind"] == "video" and x["protocol"] == "seedance")
            net_sd = MockNetwork("normal")
            out_sd = exec_mocked(sd_sample["code"], net_sd, ["--submit"])
            self.assertIn("https://cdn.example.com/seedance.mp4", out_sd)
            self.assertIn("0.12345678", out_sd)
            self.assertEqual(len([c for c in net_sd.calls if c[0] == "POST"]), 1)

            net_stuck = MockNetwork("stuck")
            out_stuck = exec_mocked(sd_sample["code"].replace("MAX_POLLS = 180", "MAX_POLLS = 3"), net_stuck, ["--submit"])
            self.assertIn("Poll cap (3) reached", out_stuck)
            self.assertEqual(len([c for c in net_stuck.calls if c[0] == "POST"]), 1)
            self.assertEqual(len([c for c in net_stuck.calls if c[0] == "GET"]), 3)
        finally:
            shutil.rmtree(tmpdir)

    def test_video_scripts_require_explicit_action(self):
        with tempfile.TemporaryDirectory() as folder:
            dump = pathlib.Path(folder) / "examples.json"
            self.run_node(["tests/test_frontend.js", "--dump-snippets", str(dump)])
            examples = json.loads(dump.read_text())
            # Only the local fake curl is on PATH. No inherited credentials.
            fake = pathlib.Path(folder) / "curl"
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            fake.chmod(0o700)
            env = {"PATH": folder, "TASK_ID": "stale_id", "HOPBASE_API_KEY": MOCK_KEY}
            for proto in ("seedance", "kling", "bailian_wan", "minimax"):
                sample = next(x for x in examples if x["protocol"] == proto)
                code = sample["code"]
                tid = "task_seed_1" if proto == "seedance" else "task_verified"
                expected = "https://api.hop-base.com" + sample["poll_endpoint"].replace("{task_id}", tid)
                net = MockNetwork("normal")
                with mock.patch.dict(os.environ, {"TASK_ID": "stale_id"}):
                    for args in ([], ["--resume"], ["--resume", ""], ["--resume", "../bad"],
                                 ["--resume", "VERIFIED_ID"], ["--submit", "--resume", tid]):
                        with self.assertRaises(SystemExit) as exc:
                            exec_mocked(code, net, args)
                        self.assertEqual(exc.exception.code == 0, not args)
                    self.assertEqual(net.calls, [])
                    result = exec_mocked(code, net, ["--resume", tid])
                    self.assertIn("0.12345678", result)
                    self.assertEqual([(m, url) for m, url, _ in net.calls], [("GET", expected)] * 2)

                def run_shell(*args):
                    return subprocess.run(["/bin/sh", "-s", "--", *args], text=True, env=env,
                                          input=sample["shell"], capture_output=True, timeout=5)
                preview = run_shell()
                self.assertEqual(preview.returncode, 0)
                self.assertEqual(json.loads(preview.stdout.split("\n", 1)[1]), sample["payload"])
                for args in (("--resume",), ("--resume", ""), ("--resume", "../bad"),
                             ("--resume", "VERIFIED_ID"), ("--submit", "--resume", tid)):
                    bad = run_shell(*args)
                    self.assertNotEqual(bad.returncode, 0)
                    self.assertEqual(bad.stdout, "")
                resumed = run_shell("--resume", tid)
                self.assertEqual(resumed.returncode, 0, resumed.stderr)
                self.assertIn(expected, resumed.stdout.splitlines())
                self.assertNotIn("-d", resumed.stdout.splitlines())
                self.assertNotIn("stale_id", resumed.stdout)
                submit = run_shell("--submit")
                self.assertEqual(submit.returncode, 0, submit.stderr)
                argv = submit.stdout.splitlines()
                self.assertIn("https://api.hop-base.com" + sample["submit_endpoint"], argv)
                self.assertEqual(argv.count("-d"), 1)
                self.assertEqual(json.loads(argv[argv.index("-d") + 1]), sample["payload"])
                self.assertNotIn("stale_id", submit.stdout)
                self.assertNotIn("/tasks/", submit.stdout)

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
