#!/usr/bin/env python3
"""Sync all live AI video generation models from HopBase official pricing API.

Zero external dependencies (Python 3 stdlib only).
Fetches https://api.hop-base.com/api/v1/models/pricing, normalizes all live video
models with verified async endpoints from https://hop-base.com/llms.txt (2026-12-17),
writes data/video-models.json, and optionally refreshes the pre-rendered static HTML
catalog and embedded JSON inside index.html so crawlers see all models without JS.

Usage:
    python3 scripts/sync_models.py
    python3 scripts/sync_models.py --update-html
    python3 scripts/sync_models.py --from-file /path/to/pricing_raw.json --update-html
"""

import argparse
import datetime
import html
import json
import pathlib
import re
import shutil
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

PRICING_URL = "https://api.hop-base.com/api/v1/models/pricing"
LLMS_TXT_VERIFIED_AT = "2026-12-17"
API_BASE = "https://api.hop-base.com"

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DEFAULT_OUT = REPO_ROOT / "data" / "video-models.json"
DEFAULT_HTML = REPO_ROOT / "index.html"

RES_ORDER = ["480p", "720p", "768p", "1080p", "2k", "4k"]

SPOTLIGHT_NON_VIDEO_IDS = (
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
    "gemini-nano-banana-3",
    "deepseek-v4.1-flash-1017-sg",
)


def spotlight_meta(mid):
    if mid in ("gpt-image-2.6-flare", "gpt-image-2.6-sunburst"):
        flavor = "Flare (speed-focused)" if mid.endswith("flare") else "Sunburst (quality/fidelity-focused)"
        return {
            "protocol": "openai_image",
            "family_label": "OpenAI GPT Image 2.6",
            "submit_endpoint": "/v1/images/generations",
            "poll_endpoint": "/v1/images/tasks?task_id={task_id}",
            "alt_endpoints": ["/v1/images/edits (editing with image; optional markup on 2.6)"],
            "async_supported": True,
            "key_group": "GPT Image (all models)",
            "highlights": [
                flavor + "; official list price same as 2.5.",
                "size: 'auto' or WIDTHxHEIGHT (sides multiple of 16, <=3840, ratio <=3:1, 655360-8294400 px); 1K/2K/4K shorthands rejected with 400.",
                "quality: auto/low/medium/high/xhigh/max; complexity (2.6 only): low/medium/high (default high).",
                "Always returns b64_json (omit response_format); svg requires n=1; gif supports frame_count/frame_duration_ms.",
                "Sync non-streaming response carries usage.cost_usd; async via 'Prefer: respond-async' header -> GET /v1/images/tasks?task_id=... terminal usage.cost_usd.",
            ],
        }
    if mid == "gemini-nano-banana-3":
        return {
            "protocol": "gemini_image",
            "family_label": "Google Gemini Image (Nano Banana)",
            "submit_endpoint": "/v1/images/generations",
            "poll_endpoint": "/v1/images/tasks?task_id={task_id}",
            "alt_endpoints": ["/v1/images/edits (Gemini Value (AI Studio) group only; Enterprise group returns 404 — pass image/images on generations)"],
            "async_supported": True,
            "key_group": "Gemini Value (AI Studio) or Gemini Official Direct (Enterprise)",
            "highlights": [
                "OpenAI Images-compatible endpoint (/v1/images/generations) — do NOT send Gemini generateContent payloads here.",
                "size / image_size: 1K / 2K / 4K documented on model card; pricing feed also lists 8k reference rate (general Gemini docs cap n<=1 at 8K).",
                "Billing differs by group: Gemini Value bills per image delivered and supports /v1/images/edits; Gemini Official Direct (Enterprise) bills by token and returns 404 on /v1/images/edits.",
                "No mask, no background='transparent', no stream=true; n capped per tier (1K<=10, 2K<=5, 4K<=2).",
                "Reconcile actual charge via usage.cost_usd (sync body / async terminal task), never pre-run estimates alone.",
            ],
        }
    return {
        "protocol": "deepseek_chat",
        "family_label": "DeepSeek V4.1 Flash (Singapore)",
        "submit_endpoint": "/v1/chat/completions",
        "poll_endpoint": "",
        "alt_endpoints": ["/v1/responses", "/v1/messages (Anthropic Messages; base URL has no /v1)"],
        "async_supported": False,
        "key_group": "DeepSeek Singapore Data Center",
        "highlights": [
            "Served from Singapore data center; '-sg' suffix is part of the exact model ID — never strip or add it.",
            "Requires DeepSeek Singapore Data Center group on the key (DeepSeek China Data Center group alone returns 404 model_not_found).",
            "1M context, up to 393,216 max output tokens; streaming, tool calling, reasoning_content, automatic prefix caching.",
            "Peak list rates shown; off-peak 50% (Mon-Fri outside 09:00-12:00 & 14:00-18:00 UTC+8, plus all weekend). Group's own rate applies on top (see console).",
            "Non-streaming responses carry usage.cost_usd and X-HopBase-Cost-USD header; streaming SSE omits cost fields — reconcile via console Usage CSV export.",
        ],
    }


def normalize_spotlight_models(raw):
    found = {}
    for group in raw.get("data", []) if isinstance(raw, dict) else []:
        platform = group.get("platform", "")
        for m in group.get("models", []):
            mid = m.get("id")
            if mid not in SPOTLIGHT_NON_VIDEO_IDS:
                continue
            # Prefer the openai-platform pricing entry (OpenAI-compatible endpoints) when listed twice
            if mid in found and found[mid]["_platform"] == "openai":
                continue
            meta = spotlight_meta(mid)
            entry = {
                "id": mid,
                "name": m.get("name") or mid,
                "platform": platform,
                "category": m.get("category") or "",
                "vendor": m.get("vendor") or platform,
                "context_window": m.get("context_window"),
                "price_unit": m.get("price_unit") or "token",
                "input": m.get("input"),
                "cached_input": m.get("cached_input"),
                "output": m.get("output"),
                "image_tiers": dict(sorted((m.get("image") or {}).items())) or None,
                "protocol": meta["protocol"],
                "family_label": meta["family_label"],
                "submit_endpoint": meta["submit_endpoint"],
                "poll_endpoint": meta["poll_endpoint"],
                "alt_endpoints": meta["alt_endpoints"],
                "async_supported": meta["async_supported"],
                "key_group": meta["key_group"],
                "highlights": meta["highlights"],
                "off_peak": None,
            }
            if mid == "deepseek-v4.1-flash-1017-sg":
                entry["off_peak"] = {
                    "input": m.get("input") * 0.5 if m.get("input") is not None else None,
                    "cached_input": m.get("cached_input") * 0.5 if m.get("cached_input") is not None else None,
                    "output": m.get("output") * 0.5 if m.get("output") is not None else None,
                    "schedule": "Mon-Fri outside 09:00-12:00 and 14:00-18:00 UTC+8, plus all weekend hours (50% of peak list rate)",
                }
            entry["_platform"] = platform
            found[mid] = entry

    ordered = []
    for mid in SPOTLIGHT_NON_VIDEO_IDS:
        if mid in found:
            item = found[mid]
            item.pop("_platform", None)
            ordered.append(item)
    return ordered


def build_availability_notes(raw, date_only):
    all_ids = []
    all_names = []
    for group in raw.get("data", []) if isinstance(raw, dict) else []:
        for m in group.get("models", []):
            all_ids.append((m.get("id") or "").lower())
            all_names.append((m.get("name") or "").lower())

    seedance26_present = any(
        ("seedance-2-6" in i or "seedance-2.6" in i) for i in all_ids
    ) or any("seedance 2.6" in n for n in all_names)
    veo_present = any("veo" in i for i in all_ids)

    notes = []
    if not seedance26_present:
        notes.append(
            {
                "label": "Seedance 2.6",
                "status": "not_listed_on_hopbase",
                "detail": "HopBase does NOT currently list Seedance 2.6 in its live pricing catalog or llms.txt video matrix as of {}. Latest ByteDance video on HopBase is Seedance 2.5 (dreamina-seedance-2-5-260628, doubao-seedance-2-5-260628-a, and 2.5 Flash). Never guess seedance-2-6-* IDs — check GET /v1/models.".format(date_only),
            }
        )
    if not veo_present:
        notes.append(
            {
                "label": "Google Veo",
                "status": "not_listed_on_hopbase",
                "detail": "HopBase does NOT currently list Google Veo (no veo-* model IDs) in its live pricing catalog as of {}. Never guess veo-* model IDs or endpoints — discover available models via GET /v1/models.".format(date_only),
            }
        )
    return notes


def fetch_raw_pricing(url=PRICING_URL, timeout=30):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "video-api-arena-sync/0.1 (+https://github.com/detongz/video-api-arena)",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError:
        # Fallback for older macOS Python builds lacking system TLS/proxy integration
        if shutil.which("curl"):
            out = subprocess.check_output(
                ["curl", "-fsSL", "--max-time", str(timeout), url],
                text=True,
            )
            return json.loads(out)
        if pathlib.Path("/etc/ssl/cert.pem").exists():
            ctx = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return json.loads(resp.read().decode("utf-8"))
        raise


def infer_resolutions(rates):
    found = []
    keys_low = [k.lower() for k in rates.keys()]
    for res in RES_ORDER:
        if any(
            k == res
            or k.startswith(res + "_")
            or k.endswith("_" + res)
            or ("_" + res + "_") in k
            for k in keys_low
        ):
            found.append(res)
    return found


def pick_default_tier(rates):
    preferred = [
        "720p_no_ref",
        "720p_silent_noref",
        "720p_audio_noref",
        "720p_voice_noref",
        "720p",
        "768p",
        "1080p_no_ref",
        "1080p_silent_noref",
        "1080p_per_second",
        "1080p",
        "motion_control_720p",
        "avatar_720p",
        "lip_sync",
    ]
    for key in preferred:
        if key in rates:
            return key
    return sorted(rates.keys())[0] if rates else ""


def classify_model(platform, m):
    mid = m["id"]
    series = (m.get("series") or "").lower()
    vendor = (m.get("vendor") or platform or "").lower()

    # Default async video task contract
    submit_path = "/v1/video/generate"
    poll_path = "/v1/video/tasks/{task_id}"
    protocol = "kling"
    family = "Kuaishou Kling"
    t2v_ready = True
    duration_min = 5
    duration_max = 10
    notes = "Async video task via POST /v1/video/generate -> GET /v1/video/tasks/{task_id}. Completed outputs expire after 24h."

    if platform == "seedance" or vendor == "bytedance" or "seedance" in mid.lower():
        family = "ByteDance Seedance"
        if mid.endswith("-sr"):
            protocol = "seedance_sr"
            t2v_ready = False
            duration_min = 4
            duration_max = 30
            notes = "Super-resolution video upscaler billed per output second (requires input video; not text-to-video)."
        else:
            protocol = "seedance"
            duration_min = 4
            duration_max = 30
            region = "China group" if mid.startswith("doubao-") else "Overseas group"
            if "2-5-flash" in mid:
                notes = f"Seedance 2.5 Flash ({region}): 4-30s (or -1), 480p/720p only (1080p/4K rejected), 24 fps, video-token billed. 24h signed output URLs."
            elif "2-5" in mid:
                notes = f"Seedance 2.5 ({region}): 4-30s (or -1), 480p/720p/1080p/4K, video-token billed. Public HTTP(S) refs only (no asset route). 24h signed output URLs."
            elif "fast" in mid or "mini" in mid:
                notes = f"Seedance 2.0 fast/mini ({region}): 480p/720p, video-token billed. Real-person refs require /v1/sd/assets upload. 24h signed output URLs."
            else:
                notes = f"Seedance 2.0 ({region}): video-token billed. Real-person ref images require POST /v1/sd/assets -> asset://id. 24h signed output URLs."

    elif platform == "bailian" or vendor == "alibaba" or series in ("wan", "happywan", "happyhorse"):
        submit_path = "/api/v1/services/aigc/video-generation/video-synthesis"
        poll_path = "/api/v1/tasks/{task_id}"
        protocol = "bailian_wan"
        family = "Alibaba Wan / HappyHorse"
        duration_min = 5
        duration_max = 15
        if mid.endswith("-i2v"):
            t2v_ready = False
            notes = "HappyHorse 1.1 Image-to-Video (first frame required). Native DashScope-compatible paths; poll until output.task_status is SUCCEEDED."
        elif mid.endswith("-r2v"):
            t2v_ready = False
            notes = "HappyHorse 1.1 Reference-to-Video (reference media required). Native DashScope-compatible paths; poll until output.task_status is SUCCEEDED."
        elif "happyhorse" in mid:
            notes = "HappyHorse 1.1 Text-to-Video. Native DashScope-compatible paths (POST /api/v1/services/aigc/video-generation/video-synthesis); poll until output.task_status is SUCCEEDED."
        else:
            notes = "Mirrors official Alibaba Wan / DashScope async paths (POST /api/v1/services/aigc/video-generation/video-synthesis, poll GET /api/v1/tasks/{task_id} until SUCCEEDED). Per-second billing."

    elif platform == "minimax" or vendor == "minimax" or mid.startswith("MiniMax-"):
        protocol = "minimax"
        family = "MiniMax Hailuo H3"
        duration_min = 4 if mid != "MiniMax-H3-Max" else 5
        duration_max = 15
        if mid == "MiniMax-H3":
            notes = "Official MiniMax v2 request shape: content[{type:'text',text}], duration 4-15s, resolution 768P or 2K, explicit ratio for T2V. 24h signed output URLs."
        elif mid == "MiniMax-H3-Max":
            notes = "Fast-generation Hailuo H3 variant: duration 5-15s, resolution 480P or 768P (no 2K), explicit ratio for T2V. 24h signed output URLs."
        elif mid == "MiniMax-H3-SelfHosted":
            notes = "Self-hosted Hailuo H3 deployment: duration 4-15s, resolution 480P/768P/1080P/2K/4K, lower per-second rate (typical render 3-6 min). 24h signed output URLs."
        else:
            notes = "Self-hosted Lite deployment of open H3 base model: 4-15s (5-15s at 480P), resolution 480P/768P/2K, ratio must be 16:9 or 9:16. 24h signed output URLs."

    elif platform == "kling" or vendor == "kling":
        family = "Kuaishou Kling"
        duration_min = 5
        duration_max = 10
        if mid == "kling-avatar":
            protocol = "kling_avatar"
            t2v_ready = False
            duration_min = 1
            duration_max = 20
            notes = "Digital human avatar: requires 1-5 portrait images + extra.sound_file or extra.audio_id. Do not pass duration (audio sets 1-20s length)."
        elif mid == "kling-lip-sync":
            protocol = "kling_lip_sync"
            t2v_ready = False
            notes = "Two-step lip sync: first call POST /v1/kling/faces with source media, then POST /v1/video/generate with session_id + face_choose."
        elif "motion-control" in mid:
            protocol = "kling_motion_control"
            t2v_ready = False
            notes = "Motion control: requires 1 character image + 1 motion video (complete human upper body). Do not pass duration (follows motion video)."
        elif mid == "kling-v4-5-preview":
            protocol = "kling"
            duration_min = 3
            duration_max = 45
            notes = "Kling 4.5 Preview: 3-45s (default 5s), 480p draft / 1080p (default; no 720p tier), always outputs sound (audio flag does not change price). T2V + first/last-frame I2V only (no shots/reference video). Per-second list billing; reconcile actual charge via usage.cost_usd."
        elif mid == "kling-v4":
            protocol = "kling"
            duration_min = 3
            duration_max = 30
            notes = "Kling 4.0: 3-30s, 720p/1080p, always outputs sound (audio flag does not change price). T2V + first-frame I2V only. Via POST /v1/video/generate -> GET /v1/video/tasks/{task_id}; reconcile actual charge via usage.cost_usd."
        elif mid == "kling-v4-flash":
            protocol = "kling"
            duration_max = 15
            notes = f"{m['name']} via POST /v1/video/generate -> GET /v1/video/tasks/{{task_id}}. Per-second list pricing; 24h signed output URLs."
        elif mid in ("kling-v3", "kling-v3-omni"):
            protocol = "kling"
            duration_max = 15
            notes = f"{m['name']}: supports standard T2V/I2V and structured multi-shot storyboards via shots object. Per-second billing; 24h signed output URLs."
        else:
            protocol = "kling"
            notes = f"{m['name']} via POST /v1/video/generate -> GET /v1/video/tasks/{{task_id}}. Per-second list pricing; 24h signed output URLs."

    return {
        "family": family,
        "protocol": protocol,
        "submit_endpoint": submit_path,
        "poll_endpoint": poll_path,
        "text_to_video_ready": t2v_ready,
        "duration_min": duration_min,
        "duration_max": duration_max,
        "notes": notes,
    }


def normalize_video_catalog(raw):
    groups = raw.get("data", []) if isinstance(raw, dict) else []
    models = []
    for group in groups:
        platform = group.get("platform", "")
        for m in group.get("models", []):
            is_video = m.get("category") == "video" or "video_generation" in (
                m.get("capabilities") or []
            )
            if not is_video:
                continue
            rates = dict(sorted((m.get("video_tokens") or {}).items()))
            meta = classify_model(platform, m)
            models.append(
                {
                    "id": m["id"],
                    "name": m.get("name") or m["id"],
                    "platform": platform,
                    "vendor": m.get("vendor") or platform,
                    "series": m.get("series") or "",
                    "family": meta["family"],
                    "price_unit": m.get("price_unit") or "second",
                    "rates": rates,
                    "default_tier": pick_default_tier(rates),
                    "supported_resolutions": infer_resolutions(rates),
                    "protocol": meta["protocol"],
                    "submit_endpoint": meta["submit_endpoint"],
                    "poll_endpoint": meta["poll_endpoint"],
                    "text_to_video_ready": meta["text_to_video_ready"],
                    "duration_min": meta["duration_min"],
                    "duration_max": meta["duration_max"],
                    "notes": meta["notes"],
                }
            )

    # Sort nicely by family order then model ID for clean display
    family_rank = {
        "ByteDance Seedance": 0,
        "Kuaishou Kling": 1,
        "Alibaba Wan / HappyHorse": 2,
        "MiniMax Hailuo H3": 3,
    }
    models.sort(key=lambda x: (family_rank.get(x["family"], 99), x["id"].lower()))

    tz_cn = datetime.timezone(datetime.timedelta(hours=8))
    fetched_at = datetime.datetime.now(tz_cn).isoformat(timespec="seconds")
    date_only = fetched_at[:10]
    related_models = normalize_spotlight_models(raw)
    return {
        "schema_version": 1,
        "fetched_at": fetched_at,
        "source_url": PRICING_URL,
        "llms_txt_url": "https://hop-base.com/llms.txt",
        "llms_txt_verified_at": LLMS_TXT_VERIFIED_AT,
        "api_base": API_BASE,
        "model_count": len(models),
        "models": models,
        "related_model_count": len(related_models),
        "related_models": related_models,
        "unavailable_models": build_availability_notes(raw, date_only),
        "gateway_facts": {
            "verified_on": date_only,
            "claude_code_base_url": "https://api.hop-base.com",
            "claude_code_no_v1": True,
            "hk_sg_no_vpn_claude_code": "Live-tested from Hong Kong / Singapore (HK/SG) on 2026-12-25: Claude Code connects directly to https://api.hop-base.com (root URL, NO /v1 suffix) without VPN.",
            "free_preflight": "GET https://api.hop-base.com/v1/models costs $0 (read-only model discovery; never creates tasks or consumes generation tokens). Unauthenticated calls return 401 missing_api_key.",
            "cost_reconciliation": "Reconcile actual spend with usage.cost_usd (USD deducted; usage.cost in CNY). Present on non-streaming chat/image/Anthropic responses (also X-HopBase-Cost-USD header) and terminal async task queries only (absent while running). Streaming SSE omits cost fields — use console Usage CSV (official cost x discount / exchange rate = charged amount).",
            "unavailable_honesty": "HopBase does not list Seedance 2.6 or Google Veo in the 2026-12-25 live pricing catalog.",
        },
    }


def fmt_rate(val, unit):
    if unit == "token":
        return f"${val:g}/1M tok"
    if val >= 0.1:
        return f"${val:.4f}/s"
    return f"${val:.5f}/s"


def render_static_catalog_rows(catalog):
    rows = []
    for m in catalog["models"]:
        mid = html.escape(m["id"])
        name = html.escape(m["name"])
        family = html.escape(m["family"])
        unit = html.escape(m["price_unit"])
        unit_label = "per 1M video tokens" if m["price_unit"] == "token" else "per output second"
        submit_ep = html.escape(m["submit_endpoint"])
        poll_ep = html.escape(m["poll_endpoint"])
        mode_tag = "" if m["text_to_video_ready"] else ' <span class="badge badge-warn">Specialized</span>'

        tier_chips = []
        for k, v in m["rates"].items():
            tier_chips.append(
                f'<span class="tier-pill"><code>{html.escape(k)}</code> {html.escape(fmt_rate(v, m["price_unit"]))}</span>'
            )
        tiers_html = " ".join(tier_chips)

        row = (
            f'          <tr data-model-id="{mid}" data-family="{family}" data-unit="{unit}" data-search="{html.escape((m["id"] + " " + m["name"] + " " + m["family"] + " " + m["vendor"]).lower())}">\n'
            f'            <td class="col-model"><strong>{name}</strong>{mode_tag}<div class="mono-sub"><code>{mid}</code></div></td>\n'
            f'            <td><span class="family-tag">{family}</span></td>\n'
            f'            <td><span class="unit-tag">{unit_label}</span></td>\n'
            f'            <td class="col-tiers"><div class="tier-list">{tiers_html}</div></td>\n'
            f'            <td class="col-ep"><div><code>POST {submit_ep}</code></div><div class="mono-sub"><code>GET {poll_ep}</code></div></td>\n'
            f'            <td class="col-act"><div class="row-actions"><button type="button" class="btn-mini" data-load-slot="a" data-id="{mid}">Load A</button><button type="button" class="btn-mini" data-load-slot="b" data-id="{mid}">Load B</button></div></td>\n'
            f'          </tr>'
        )
        rows.append(row)
    return "\n".join(rows)


def fmt_usd_per_m(val):
    if val is None:
        return "—"
    if val >= 1:
        return f"${val:g}"
    if val >= 0.01:
        return f"${val:.4f}".rstrip("0").rstrip(".")
    return f"${val:.6f}".rstrip("0").rstrip(".")


def render_spotlight_rows(catalog):
    rows = []
    for m in catalog.get("related_models", []):
        mid = html.escape(m["id"])
        name = html.escape(m["name"])
        cat = html.escape(m["category"])
        if m["category"] == "image":
            price_bits = [
                f"in {fmt_usd_per_m(m['input'])}/1M tok",
                f"cached {fmt_usd_per_m(m['cached_input'])}",
                f"out {fmt_usd_per_m(m['output'])}/1M tok",
            ]
            if m.get("image_tiers"):
                price_bits.append(
                    "ref/img "
                    + ", ".join(f"{k} ${v:g}" for k, v in m["image_tiers"].items())
                )
            price_html = "; ".join(html.escape(x) for x in price_bits)
            unit_label = "Image (per 1M tokens; ref tiers where listed)"
        else:
            price_html = (
                f"Peak: in {fmt_usd_per_m(m['input'])} / cached {fmt_usd_per_m(m['cached_input'])} / "
                f"out {fmt_usd_per_m(m['output'])} per 1M tok; off-peak 50%: in {fmt_usd_per_m(m['off_peak']['input'])} / "
                f"out {fmt_usd_per_m(m['off_peak']['output'])} (Mon–Fri outside 09:00–12:00 &amp; 14:00–18:00 UTC+8, all weekend)"
            )
            unit_label = "Chat LLM (per 1M tokens, peak/off-peak)"
        ep_html = f"<code>POST {html.escape(m['submit_endpoint'])}</code>"
        if m.get("async_supported"):
            ep_html += f"<div class='mono-sub'><code>GET {html.escape(m['poll_endpoint'])}</code></div>"
        else:
            ep_html += "<div class='mono-sub'>Also: <code>/v1/responses</code> · <code>/v1/messages</code> (no <code>/v1</code> base)</div>"
        group_html = html.escape(m["key_group"])
        notes_html = "<br>".join(html.escape(h) for h in m["highlights"][:2])
        rows.append(
            f'          <tr data-spotlight-id="{mid}">\n'
            f'            <td class="col-model"><strong>{name}</strong> <span class="badge badge-muted">{cat}</span><div class="mono-sub"><code>{mid}</code></div></td>\n'
            f'            <td><span class="unit-tag">{unit_label}</span><div class="mono-sub">{price_html}</div><div class="mono-sub">Key group: {group_html}</div></td>\n'
            f'            <td class="col-ep">{ep_html}<div class="mono-sub" style="margin-top:4px;">{notes_html}</div></td>\n'
            f'            <td class="col-act"><button type="button" class="btn-mini" data-show-spotlight="{mid}">View Payload &amp; Cost</button></td>\n'
            f'          </tr>'
        )
    return "\n".join(rows)


def render_availability_html(catalog):
    items = catalog.get("unavailable_models", [])
    if not items:
        return '<div class="notice-box info"><strong>Live catalog check:</strong> previously flagged models now appear in the live pricing feed; still confirm scope via <code>GET /v1/models</code>.</div>'
    lis = "".join(
        f"<li><strong>{html.escape(x['label'])} — NOT available on HopBase right now:</strong> {html.escape(x['detail'])}</li>"
        for x in items
    )
    return (
        f'<strong>Availability honesty check ({html.escape(catalog["fetched_at"][:10])} live pricing API):</strong>'
        f"<ul style=\"margin:6px 0 0 18px;padding:0;\">{lis}</ul>"
    )


def update_index_html(html_path, catalog):
    content = html_path.read_text(encoding="utf-8")

    # Replace embedded JSON
    json_payload = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"))
    json_block = (
        "<!-- SYNC:MODELS_JSON_START -->\n"
        f'  <script id="video-models-data" type="application/json">{json_payload}</script>\n'
        "  <!-- SYNC:MODELS_JSON_END -->"
    )
    content, n_json = re.subn(
        r"<!-- SYNC:MODELS_JSON_START -->.*?<!-- SYNC:MODELS_JSON_END -->",
        lambda _m: json_block,
        content,
        flags=re.DOTALL,
    )

    # Replace static catalog rows
    rows_html = render_static_catalog_rows(catalog)
    rows_block = (
        "<!-- SYNC:CATALOG_ROWS_START -->\n"
        f"{rows_html}\n"
        "          <!-- SYNC:CATALOG_ROWS_END -->"
    )
    content, n_rows = re.subn(
        r"<!-- SYNC:CATALOG_ROWS_START -->.*?<!-- SYNC:CATALOG_ROWS_END -->",
        lambda _m: rows_block,
        content,
        flags=re.DOTALL,
    )

    # Update sync date stamps if marked
    date_only = catalog["fetched_at"][:10]
    content = re.sub(
        r"<!-- SYNC:DATE_START -->.*?<!-- SYNC:DATE_END -->",
        f"<!-- SYNC:DATE_START -->{date_only}<!-- SYNC:DATE_END -->",
        content,
        flags=re.DOTALL,
    )
    content = re.sub(
        r"<!-- SYNC:COUNT_START -->.*?<!-- SYNC:COUNT_END -->",
        f"<!-- SYNC:COUNT_START -->{catalog['model_count']}<!-- SYNC:COUNT_END -->",
        content,
        flags=re.DOTALL,
    )

    related_block = (
        "<!-- SYNC:RELATED_ROWS_START -->\n"
        f"{render_spotlight_rows(catalog)}\n"
        "          <!-- SYNC:RELATED_ROWS_END -->"
    )
    content, n_rel = re.subn(
        r"<!-- SYNC:RELATED_ROWS_START -->.*?<!-- SYNC:RELATED_ROWS_END -->",
        lambda _m: related_block,
        content,
        flags=re.DOTALL,
    )

    avail_block = (
        "<!-- SYNC:AVAILABILITY_START -->"
        f"{render_availability_html(catalog)}"
        "<!-- SYNC:AVAILABILITY_END -->"
    )
    content, n_avail = re.subn(
        r"<!-- SYNC:AVAILABILITY_START -->.*?<!-- SYNC:AVAILABILITY_END -->",
        lambda _m: avail_block,
        content,
        flags=re.DOTALL,
    )

    if n_json != 1 or n_rows != 1 or n_rel != 1 or n_avail != 1:
        raise RuntimeError(
            f"Expected 1 marker each in {html_path}, found json={n_json}, rows={n_rows}, related={n_rel}, availability={n_avail}"
        )

    html_path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(
        description="Sync live AI video models from HopBase official pricing API."
    )
    parser.add_argument(
        "--from-file",
        type=pathlib.Path,
        default=None,
        help="Read raw pricing JSON from local file instead of fetching live HTTP.",
    )
    parser.add_argument(
        "--out",
        type=pathlib.Path,
        default=DEFAULT_OUT,
        help=f"Output JSON path (default: {DEFAULT_OUT}).",
    )
    parser.add_argument(
        "--update-html",
        action="store_true",
        help="Also update embedded JSON and static HTML catalog table in index.html.",
    )
    parser.add_argument(
        "--html",
        type=pathlib.Path,
        default=DEFAULT_HTML,
        help=f"Target HTML file for --update-html (default: {DEFAULT_HTML}).",
    )
    args = parser.parse_args()

    if args.from_file:
        raw = json.loads(args.from_file.read_text(encoding="utf-8"))
    else:
        raw = fetch_raw_pricing()

    catalog = normalize_video_catalog(raw)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"Synced {catalog['model_count']} video models -> {args.out} (fetched_at={catalog['fetched_at']})"
    )

    if args.update_html:
        update_index_html(args.html, catalog)
        print(f"Updated static HTML catalog & embedded JSON -> {args.html}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
