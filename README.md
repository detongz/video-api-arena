# Video API Arena

**Live Web App:** https://detongz.github.io/video-api-arena/ · **Companion Agent Skill:** https://detongz.github.io/hopbase-api-skill/

**[Register for HopBase](https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=video_api_arena)** · Partner link. I may earn a commission on qualifying purchases at no extra cost to you.

On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. [Backup registration link](https://api.hop-base.com/login?tab=register&inv=d8cb8ays) (same code without campaign tags) · [Pricing without a referral](https://hop-base.com/pricing)

### How do I check the first charge for a video?

1. Compare estimates in Mode 1 without a key. If you already have an account, use your existing key.
2. [Check model access locally](https://detongz.github.io/video-api-arena/#model-access-check) with `GET /v1/models` ($0). If the ID is missing, verify the key’s model group before paying.
3. If you need funds, open **Recharge** in the console. Compare the fee, total due and amount credited. [Payment steps](https://hop-base.com/blog/ai-api-payment-methods-alipay-wechat-card) · [Already paid but getting HTTP 402?](https://detongz.github.io/hopbase-api-skill/#check-402)
4. [Look up the original task](https://detongz.github.io/video-api-arena/#resume-video). Compare its final `usage.cost_usd` with Console → Usage once per task ID. The group multiplier is included. If the field is missing, leave the charge pending.

**Example only.** Two lookups of the same completed Kling task each show $0.40. Record $0.40 once. `usage.cost` shows that same charge in CNY.

A zero-build, dark-mode **AI Video API Comparator & BYOK Blind A/B Arena** covering all **39 live video generation models** across **Kuaishou Kling 4.5 Preview / 4.0 / 3.0 / 2.6 / Avatar / Lip Sync** (16 models), **ByteDance Seedance 2.5 / 2.0** (12 models), **Alibaba Wan 3.0 & HappyHorse 1.1** (7 models), and **MiniMax Hailuo H3** (4 models) — plus a **2026-12-25 cross-modality spotlight** for GPT Image 2.6, Nano Banana 3, and DeepSeek V4.1 Flash Singapore on the same gateway.

Every video model ID, billing unit, official USD list price tier, and async endpoint path is synced directly from the live HopBase pricing API (`https://api.hop-base.com/api/v1/models/pricing`) — **live snapshot fetched `2026-12-25` (`2026-12-25T00:58:06+08:00`)** — with endpoints and parameter bounds checked against `https://hop-base.com/llms.txt` (document `Last updated: 2026-12-17`, re-checked `2026-12-25`) and `https://hop-base.com/en/llms-full.txt` (checked `2026-12-25`). **Zero fabricated latency benchmarks, win rates, or synthetic sample videos.**

> **Honest Availability Note (`2026-12-25`): HopBase does NOT list `Seedance 2.6` or Google `Veo`.**
> Verified against the live public pricing feed (`GET https://api.hop-base.com/api/v1/models/pricing`) on `2026-12-25`: there are **0** Seedance 2.6 model IDs and **0** `veo-*` model IDs. Do not guess `seedance-2-6-*` or `veo-*` IDs. The latest ByteDance Seedance on HopBase is the **2.5 series** (`dreamina-seedance-2-5-260628`, `doubao-seedance-2-5-260628-a`, and 2.5 Flash `261115`), and the newest Kling video entry is **`kling-v4-5-preview`**. Always confirm exact IDs for your own key with a $0 `GET https://api.hop-base.com/v1/models` call.

---

## Live Verified Video Pricing Snapshot (`2026-12-25`, 39 Models)

Source: `GET https://api.hop-base.com/api/v1/models/pricing` (public, no auth required). Token-billed Seedance models charge per **1M output video tokens** (lower per-token unit rate at 4K reflects higher token count per second — verify actual spend via **`usage.cost_usd`** in the terminal task response). Per-second models charge per **output second**. Official list rates are reference prices; group rates/discounts are shown in your console and reconciled by `usage.cost_usd`.

### ByteDance Seedance (12 models — latest is 2.5; NO Seedance 2.6 on HopBase)

| Model ID | Unit | Live USD List Rates | Submit Endpoint |
| --- | --- | --- | --- |
| `doubao-seedance-2-0-260128-a` | 1M video tokens | `1080p_no_ref` $7.5, `1080p_with_ref` $4.559, `480p_no_ref` $6.765, `480p_with_ref` $4.118, `720p_no_ref` $6.765, `720p_with_ref` $4.118 | `POST /v1/video/generate` |
| `doubao-seedance-2-0-fast-260128-a` | 1M video tokens | `480p_no_ref` $5.441, `480p_with_ref` $3.235, `720p_no_ref` $5.441, `720p_with_ref` $3.235 | `POST /v1/video/generate` |
| `doubao-seedance-2-0-mini-260615-a` | 1M video tokens | `480p_no_ref` $3.382, `480p_with_ref` $2.059, `720p_no_ref` $3.382, `720p_with_ref` $2.059 | `POST /v1/video/generate` |
| `doubao-seedance-2-5-260628-a` | 1M video tokens | `1080p_no_ref` $11.324, `1080p_with_ref` $6.765, `480p_no_ref` $10.294, `480p_with_ref` $6.176, `4k_no_ref` $4.559, `4k_with_ref` $2.794, `720p_no_ref` $10.294, `720p_with_ref` $6.176 | `POST /v1/video/generate` |
| `doubao-seedance-2-5-flash-261115-a` | 1M video tokens | `480p_no_ref` $6.765, `480p_with_ref` $4.118, `720p_no_ref` $6.765, `720p_with_ref` $4.118 | `POST /v1/video/generate` |
| `dreamina-seedance-2-0-260128` | 1M video tokens | `1080p_no_ref` $7.7, `1080p_with_ref` $4.7, `480p_no_ref` $7, `480p_with_ref` $4.3, `4k_no_ref` $4, `4k_with_ref` $2.4, `720p_no_ref` $7, `720p_with_ref` $4.3 | `POST /v1/video/generate` |
| `dreamina-seedance-2-0-260128-sr` | output sec | `1080p_per_second` $0.2544, `1080p_with_ref_per_second` $0.1588, `4k_per_second` $0.7206, `4k_with_ref_per_second` $0.4412 | `POST /v1/video/generate` |
| `dreamina-seedance-2-0-fast-260128` | 1M video tokens | `480p_no_ref` $5.6, `480p_with_ref` $3.3, `720p_no_ref` $5.6, `720p_with_ref` $3.3 | `POST /v1/video/generate` |
| `dreamina-seedance-2-0-mini-260615` | 1M video tokens | `480p_no_ref` $3.5, `480p_with_ref` $2.1, `720p_no_ref` $3.5, `720p_with_ref` $2.1 | `POST /v1/video/generate` |
| `dreamina-seedance-2-5-260628` | 1M video tokens | `1080p_no_ref` $11.7, `1080p_with_ref` $7, `480p_no_ref` $10.7, `480p_with_ref` $6.4, `4k_no_ref` $4.7, `4k_with_ref` $2.9, `720p_no_ref` $10.7, `720p_with_ref` $6.4 | `POST /v1/video/generate` |
| `dreamina-seedance-2-5-260628-sr` | output sec | `1080p_per_second` $0.3804, `1080p_with_ref_per_second` $0.2324, `4k_per_second` $1.0304, `4k_with_ref_per_second` $0.6244 | `POST /v1/video/generate` |
| `dreamina-seedance-2-5-flash-261115` | 1M video tokens | `480p_no_ref` $7, `480p_with_ref` $4.3, `720p_no_ref` $7, `720p_with_ref` $4.3 | `POST /v1/video/generate` |

### Kuaishou Kling (16 models — now including `kling-v4-5-preview`)

| Model ID | Unit | Live USD List Rates | Submit Endpoint |
| --- | --- | --- | --- |
| `kling-avatar` | output sec | `avatar_1080p` $0.1176, `avatar_720p` $0.05882 | `POST /v1/video/generate` |
| `kling-lip-sync` | output sec | `lip_sync` $0.01471 | `POST /v1/video/generate` |
| `kling-o1` | output sec | `1080p_silent_noref` $0.1176, `1080p_silent_ref` $0.1765, `2k_silent_noref` $0.1765, `2k_silent_ref` $0.2647, `4k_silent_noref` $0.2647, `4k_silent_ref` $0.3971, `720p_silent_noref` $0.08824, `720p_silent_ref` $0.1324, `multi_elements_1080p` $0.1765, `multi_elements_2k` $0.2647, `multi_elements_4k` $0.3971, `multi_elements_720p` $0.1324 | `POST /v1/video/generate` |
| `kling-v1-6` | output sec | `1080p_silent_noref` $0.1029, `2k_silent_noref` $0.1471, `4k_silent_noref` $0.2206, `720p_silent_noref` $0.05882, `multi_elements_1080p` $0.1471, `multi_elements_2k` $0.1765, `multi_elements_4k` $0.2118, `multi_elements_720p` $0.08824 | `POST /v1/video/generate` |
| `kling-v2-0` | output sec | `1080p_silent_noref` $0.1029, `2k_silent_noref` $0.1471, `4k_silent_noref` $0.2206, `720p_silent_noref` $0.05882 | `POST /v1/video/generate` |
| `kling-v2-1` | output sec | `1080p_silent_noref` $0.1029, `2k_silent_noref` $0.1471, `4k_silent_noref` $0.2206, `720p_silent_noref` $0.05882 | `POST /v1/video/generate` |
| `kling-v2-5-turbo` | output sec | `1080p_silent_noref` $0.07353, `720p_silent_noref` $0.04412 | `POST /v1/video/generate` |
| `kling-v2-6` | output sec | `1080p_audio_noref` $0.1471, `1080p_silent_noref` $0.07353, `2k_audio_noref` $0.2206, `2k_silent_noref` $0.1103, `4k_audio_noref` $0.3309, `4k_silent_noref` $0.1647, `720p_silent_noref` $0.04412, `motion_control_1080p` $0.1176, `motion_control_2k` $0.1765, `motion_control_4k` $0.2647, `motion_control_720p` $0.07353 | `POST /v1/video/generate` |
| `kling-v2-6-motion-control` | output sec | `motion_control_1080p` $0.1176, `motion_control_720p` $0.07353 | `POST /v1/video/generate` |
| `kling-v3` | output sec | `1080p_audio_noref` $0.1765, `1080p_silent_noref` $0.1176, `2k_audio_noref` $0.2206, `2k_silent_noref` $0.1471, `4k_audio_noref` $0.4412, `4k_silent_noref` $0.4412, `720p_audio_noref` $0.1324, `720p_silent_noref` $0.08824, `motion_control_1080p` $0.1765, `motion_control_2k` $0.2647, `motion_control_4k` $0.3971, `motion_control_720p` $0.1324 | `POST /v1/video/generate` |
| `kling-v3-motion-control` | output sec | `motion_control_1080p` $0.1765, `motion_control_2k` $0.2647, `motion_control_4k` $0.3971, `motion_control_720p` $0.1324 | `POST /v1/video/generate` |
| `kling-v3-omni` | output sec | `1080p_audio_noref` $0.1471, `1080p_audio_ref` $0.1765, `1080p_silent_noref` $0.1176, `1080p_silent_ref` $0.1765, `2k_audio_noref` $0.1765, `2k_audio_ref` $0.2206, `2k_silent_noref` $0.1471, `2k_silent_ref` $0.2206, `4k_audio_noref` $0.4412, `4k_silent_noref` $0.4412, `720p_audio_noref` $0.1176, `720p_audio_ref` $0.1324, `720p_silent_noref` $0.08824, `720p_silent_ref` $0.1324, `multi_elements_1080p` $0.1765, `multi_elements_2k` $0.2206, `multi_elements_720p` $0.1324 | `POST /v1/video/generate` |
| `kling-v3-turbo` | output sec | `1080p_voice_noref` $0.1471, `2k_voice_noref` $0.1765, `4k_voice_noref` $0.2118, `720p_voice_noref` $0.1176 | `POST /v1/video/generate` |
| `kling-v4` | output sec | `1080p_audio_noref` $0.2206, `1080p_silent_noref` $0.2206, `720p_audio_noref` $0.1471, `720p_silent_noref` $0.1471 | `POST /v1/video/generate` |
| `kling-v4-5-preview` | output sec | `1080p_audio_noref` $0.2206, `1080p_silent_noref` $0.2206, `480p_audio_noref` $0.05882, `480p_silent_noref` $0.05882 | `POST /v1/video/generate` |
| `kling-v4-flash` | output sec | `720p_audio_noref` $0.08824, `720p_silent_noref` $0.08824 | `POST /v1/video/generate` |

### Alibaba Wan / HappyHorse (7 models)

> **Base URL Gotcha (NO `/v1` suffix!):** Alibaba Wan 3.0 & HappyHorse 1.1 mirror DashScope's native paths (`/api/v1/services/aigc/video-generation/video-synthesis` and `/api/v1/tasks/{task_id}`). Point your client base URL to `https://api.hop-base.com` **without** `/v1`, otherwise requests hit `/v1/api/v1/...` (`HTTP 404`).

| Model ID | Unit | Live USD List Rates | Submit Endpoint |
| --- | --- | --- | --- |
| `happyhorse-1.1-i2v` | output sec | `1080p` $0.1765, `480p` $0.06618, `720p` $0.1324 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `happyhorse-1.1-r2v` | output sec | `1080p` $0.1765, `480p` $0.06618, `720p` $0.1324 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `happyhorse-1.1-t2v` | output sec | `1080p` $0.1765, `480p` $0.06618, `720p` $0.1324 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `happywan` | output sec | `1080p` $0.1765, `480p` $0.04412, `720p` $0.08824 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `happywan-prime` | output sec | `1080p` $0.2647, `480p` $0.06618, `720p` $0.1324 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `wan3.0-video` | output sec | `1080p` $0.1765, `480p` $0.04412, `720p` $0.08824 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |
| `wan3.0-video-prime` | output sec | `1080p` $0.2647, `480p` $0.06618, `720p` $0.1324 | `POST /api/v1/services/aigc/video-generation/video-synthesis` |

### MiniMax Hailuo H3 (4 models)

| Model ID | Unit | Live USD List Rates | Submit Endpoint |
| --- | --- | --- | --- |
| `MiniMax-H3` | output sec | `2k` $0.1300, `768p` $0.08000 | `POST /v1/video/generate` |
| `MiniMax-H3-Max` | output sec | `480p` $0.05000, `768p` $0.08000 | `POST /v1/video/generate` |
| `MiniMax-H3-SelfHosted` | output sec | `1080p` $0.07353, `2k` $0.09191, `480p` $0.04368, `4k` $0.1103, `768p` $0.05515 | `POST /v1/video/generate` |
| `MiniMax-H3-SelfHosted-Lite` | output sec | `2k` $0.1300, `480p` $0.05000, `768p` $0.08000 | `POST /v1/video/generate` |

---

## 2026-12-25 Cross-Modality Spotlight (Image & LLM Models on the Same Gateway)

These four requested IDs are **image or chat models, not video generators**. They are pre-rendered in their own table on the live page (outside the 39-model video comparator) with interactive JSON and Python runner previews.

| Model ID | Live USD List Rates | Verified Endpoints | Required Key Group |
| --- | --- | --- | --- |
| `gpt-image-2.6-flare` | Input $5 / cached $1.25 / output $30 per 1M tokens | `POST /v1/images/generations` (+ async header `Prefer: respond-async` → `GET /v1/images/tasks?task_id={task_id}`) | GPT Image (all models) |
| `gpt-image-2.6-sunburst` | Input $5 / cached $1.25 / output $30 per 1M tokens | `POST /v1/images/generations` (+ async header `Prefer: respond-async` → `GET /v1/images/tasks?task_id={task_id}`) | GPT Image (all models) |
| `gemini-nano-banana-3` | Input $1.5 / cached $0.075 / output $30 per 1M tokens; pricing-feed per-image reference tiers: `1k` $0.0336, `2k` $0.0504, `4k` $0.1134, `8k` $0.3402 | `POST /v1/images/generations` (+ async header `Prefer: respond-async` → `GET /v1/images/tasks?task_id={task_id}`) | Gemini Value (AI Studio) or Gemini Official Direct (Enterprise) |
| `deepseek-v4.1-flash-1017-sg` | Input $0.294118 / cached $0.00588235 / output $1.17647 per 1M tokens; **off-peak 50%**: input $0.1471 / cached $0.002941 / output $0.5882 per 1M tokens (Mon–Fri outside `09:00–12:00` & `14:00–18:00` UTC+8, plus all weekend) | `POST /v1/chat/completions` · `POST /v1/responses` · `POST /v1/messages` (Anthropic base has no `/v1`) | DeepSeek Singapore Data Center |

Key constraints verified from `llms-full.txt` (`2026-12-25`):

- **`kling-v4-5-preview`** (video, included in the 39-model comparator): `3–45s` duration (default `5`), resolutions `480p` (draft) and `1080p` (model default; **no 720p tier**) at `$0.05882/s` and `$0.2206/s` official list rates; **always outputs sound** (`audio` flag does not change price, even `audio=false`); supports T2V and first/last-frame I2V only (no `shots`, reference video, subjects, or `extra`). `kling-v4` accepts `3–30s`, `720p`/`1080p`, and is also always-sound.
- **`gpt-image-2.6-flare` / `gpt-image-2.6-sunburst`** (Flare = speed-focused, Sunburst = quality/fidelity-focused): `size` must be `"auto"` or `WIDTHxHEIGHT` (sides multiple of 16, each side ≤ 3840, ratio ≤ 3:1, total pixels `655360–8294400`) — **`1K`/`2K`/`4K` shorthands return `400`** (unbilled). `quality` accepts `auto`/`low`/`medium`/`high`/`xhigh`/`max`; `2.6` adds `complexity` (`low`/`medium`/`high`, default `high`), `output_format` `svg` (`n=1`) and `gif`, and `markup` on `/v1/images/edits` (cannot combine `markup` with `mask`). Responses **always return `b64_json`** — omit `response_format` (never expect a URL). Keys from chat-only groups such as Codex Plus/Pro get `404` on `gpt-image-*`.
- **`gemini-nano-banana-3`**: use **OpenAI Images-compatible** `POST /v1/images/generations` (do **not** send Gemini `:generateContent` JSON to image endpoints). Supports `size` / `image_size` `1K`/`2K`/`4K` (general Gemini docs also describe `8K` within model tiers with `n ≤ 1`, matching the pricing feed's `8k` reference key; the model parameter card lists `1K/2K/4K`) and 10 `aspect_ratio` values (`1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, `21:9`). No `mask`, no `background: "transparent"`, no `stream: true`. Group difference: **Gemini Value (AI Studio)** bills per image delivered and supports `POST /v1/images/edits`; **Gemini Official Direct (Enterprise)** bills by token and `/v1/images/edits` returns `404` (send `image`/`images` on `/v1/images/generations`).
- **`deepseek-v4.1-flash-1017-sg`**: exact ID keeps `-sg` (never strip it). Served from a Singapore data center in the **DeepSeek Singapore Data Center** group (any user can add this group to a key; a key with only DeepSeek China Data Center gets `404 model_not_found`). 1M context, up to `393,216` max output tokens, streaming, tool calling, `reasoning_content`, prefix caching. Official list peak rates are `$0.2941` in / `$0.005882` cached / `$1.176` out per 1M tokens (exact feed values derive from CNY ¥2 / ¥0.04 / ¥8 at FX `6.8`); off-peak is 50% (`$0.1471` / `$0.002941` / `$0.5882`). The group's own rate applies on top of official list — check console pricing and reconcile actual spend via `usage.cost_usd` / Usage CSV.

---

## Claude Code from HK / Singapore (No VPN) + $0 Preflight & `usage.cost_usd` Reconciliation

**Live-tested from Hong Kong / Singapore (HK/SG) on `2026-12-25`: Claude Code connects directly to HopBase without a VPN.**

Set `ANTHROPIC_BASE_URL` to the **root address `https://api.hop-base.com` with NO `/v1` suffix** (the Anthropic client appends `/v1/messages` itself; adding `/v1` hits `/v1/v1/messages` → `HTTP 404`):

```bash
export ANTHROPIC_BASE_URL="https://api.hop-base.com"
export ANTHROPIC_AUTH_TOKEN="$HOPBASE_API_KEY"
claude
```

- `~/.claude/settings.json` `env` values override shell variables — check both if `401`/`404` persists.
- `Claude Max (ccmax)` keys work **only inside the Claude Code client**; direct SDK calls need a group such as `Claude Max Enterprise`.
- Latest Claude IDs on the 2026-12-25 catalog include `claude-opus-5-6` (`$4` in / `$20` out per 1M tok, cached `$0.20`) and `claude-sonnet-5-6` (`$2` in / `$10` out, cached `$0.10`) — 1M context, adaptive thinking always on (default effort `medium`).

### Zero-Cost Self-Check (`GET /v1/models` costs $0)

`GET https://api.hop-base.com/v1/models` is a **read-only, $0** endpoint: it returns the union of model IDs across all groups attached to your key and consumes zero generation tokens or tasks. Calling it without a key returns `401 missing_api_key` (also $0). The live Arena page has a built-in **Run $0 GET /v1/models Self-Check** panel (sessionStorage-only key handling) that checks Model A, Model B, and all spotlight IDs at once.

Python stdlib version (also pre-rendered on the live page):

```python
import json, os, urllib.request

api_key = os.environ.get("HOPBASE_API_KEY", "").strip()
if not api_key:
    raise SystemExit("Export HOPBASE_API_KEY locally first.")

req = urllib.request.Request(
    "https://api.hop-base.com/v1/models",
    headers={"Authorization": "Bearer " + api_key, "Accept": "application/json"},
    method="GET",
)
with urllib.request.urlopen(req, timeout=15) as resp:
    payload = json.loads(resp.read().decode("utf-8"))
ids = sorted(m["id"] for m in payload.get("data", []) if m.get("id"))
print("Models enabled for this key ($0 check):", len(ids))
print("Claude 5.6 Sonnet in scope:", "claude-sonnet-5-6" in ids)
print("DeepSeek SG in scope:", "deepseek-v4.1-flash-1017-sg" in ids)
print("Reconcile any later paid run via usage.cost_usd, never estimates alone.")
```

### `usage.cost_usd` 核账提醒 (Billing Reconciliation)

- **`usage.cost_usd`** = **final USD amount actually deducted from your balance** (already includes your key-group rate multiplier — **do not multiply `usage.cost_usd` by a group rate again**); **`usage.cost`** = same charge in CNY (`currency` is always `"CNY"`). For [Kling](https://hop-base.com/en/docs/media/kling) and [Seedance](https://hop-base.com/en/docs/media/seedance), count each unique `task_id`'s terminal `usage.cost_usd` once, and keep **settled**, **failed** (can show `$0` when unbilled), and **pending/in-progress** (`usage.cost_usd` absent until settlement) tasks separate. Pre-run list-price formulas and estimates on this site are **not invoices**.
- **Async tasks (video & async images):** `usage.cost_usd` appears on **terminal** queries (`GET /v1/video/tasks/{task_id}`, `GET /api/v1/tasks/{task_id}`, `GET /v1/images/tasks?task_id=...`) only, returned only to the creating API key. It is **absent while running**. Unbilled failed tasks report `0`; an image task that fails after its charge was settled reports the real settled charge. Root-level `cost` on image task responses was removed — read `usage.cost_usd` / `usage.cost`.
- **Sync non-streaming responses** (Chat Completions, Images, Anthropic Messages): carry body `usage.cost_usd` plus `X-HopBase-Cost-USD` response header (`X-HopBase-Cost` in CNY). If an image call runs >~40s, headers may already be sent — read body `usage.cost_usd`.
- **Streaming SSE responses** (chat / Claude) carry **neither** `usage.cost_usd` nor `X-HopBase-Cost-USD`: check **Console → Usage** and export itemised CSV (up to 50,000 rows and 400 days per file) to reconcile line by line: `official cost × discount ÷ exchange rate = charged amount`.

---

## 3 Real Integration Proofs (Pain → Source → Verifiable Bill)

The homepage **3 Real Integration Proofs** block (`#proofs`) packages three real, re-verifiable integration proofs — **no fabricated customer cases, fake testimonials, or invented paid invoices**:

1. **Seedance 2.5 / Kling 4.5 timeout handling (GET vs POST) → safe polling source:**
   - **Pain:** Accepted video tasks cannot be cancelled. Distinguish a **GET poll timeout** (when you already have `task_id` — safe to resume free `GET /v1/video/tasks/{task_id}`) from a **POST submit timeout** (no `task_id` received — blindly re-POSTing risks creating a second separately billed task if the first submit was accepted). Kling 4.5 Preview (`kling-v4-5-preview`) 1080p list is `$0.2206/s` (5s = `$1.103` list before group multiplier); Seedance 2.5 `duration: -1` pre-authorizes up to 30s. Polling `GET` is `$0`.
   - **Source:** [`detongz/seedance-2-5-safe-polling`](https://github.com/detongz/seedance-2-5-safe-polling) — zero-dependency Python client with `submit_once()` single-POST guard, free `GET /v1/video/tasks` inspection, and `--resume-task-id` with 0 POSTs ([36/36 offline checks passed at 3c49967](https://github.com/detongz/seedance-2-5-safe-polling/tree/3c49967)). **Shared/concurrent account caveat:** on a shared account, even a single new task in `GET /v1/video/tasks` can belong to another submitter — if you lost the ID, verify ownership before resuming (default client stops on missing ID; `--single-writer-recovery` is opt-in for single-writer accounts only). Kling 4.5 uses the same async submit/poll paths; Arena Mode 2 persists received `task_id` values in `localStorage` and flags ambiguous submits (timeout/disconnect/5xx/missing ID) as pending verification instead of failing/re-POSTing.
   - **Verifiable bill:** For [Kling](https://hop-base.com/en/docs/media/kling) and [Seedance](https://hop-base.com/en/docs/media/seedance), count each unique `task_id`'s terminal root `usage.cost_usd` once — it already includes your key-group multiplier (do not multiply again; not CNY `usage.cost`). Separate failed jobs (`$0` when unbilled) and pending/in-progress jobs (awaiting settlement) from settled charges.
2. **GPT Image 1.5 → 2.6 retirement + `>40s fake HTTP 200` → 3-step `usage.cost_usd` reconciliation:**
   - **Pain:** `gpt-image-1.5` is absent from the 2026-12-25 live pricing feed and model table (removed IDs drop from `GET /v1/models` and return `404 model_not_found`). Migrate to `gpt-image-2.6-flare` / `gpt-image-2.6-sunburst` (`size: "auto"` or `WIDTHxHEIGHT`, never `"1K"`; omit `response_format`, always `b64_json`). Past ~40s the server sends HTTP `200` + whitespace keep-alives, so status stays `200` even on later failure.
   - **Source:** Payload + runner in the homepage Spotlight and official GPT Image doc (`https://hop-base.com/en/docs/media/gpt-image`).
   - **3-step bill check:** (1) set read timeout ≥ `300s`, parse body JSON after whitespace keep-alives and require no `error` + non-empty `data[].b64_json` (never trust HTTP 200); (2) read body `usage.cost_usd` (USD) instead of `X-HopBase-Cost-USD` (headers already sent after ~40s) or CNY `usage.cost`; (3) for `Prefer: respond-async` read terminal `GET /v1/images/tasks?task_id=...` `usage.cost_usd` (absent while running; unbilled fail `0`; root `cost` removed), and for SSE use Console → Usage CSV.
3. **Claude Code + DeepSeek V4.1 SG in HK/SG without VPN → root URL (no `/v1`) + $0 preflight:**
   - **Pain:** Appending `/v1` to `ANTHROPIC_BASE_URL` hits `/v1/v1/messages` (404); keys without `DeepSeek Singapore Data Center` get `404 model_not_found` on `deepseek-v4.1-flash-1017-sg`.
   - **Source (one-click copy on page):**

     ```bash
     curl -sS https://api.hop-base.com/v1/models \
       -H "Authorization: Bearer $HOPBASE_API_KEY" | python3 -m json.tool | grep deepseek-v4.1-flash-1017-sg

     export ANTHROPIC_BASE_URL="https://api.hop-base.com"
     export ANTHROPIC_AUTH_TOKEN="$HOPBASE_API_KEY"
     export ANTHROPIC_MODEL="deepseek-v4.1-flash-1017-sg"
     export ANTHROPIC_DEFAULT_HAIKU_MODEL="deepseek-v4.1-flash-1017-sg"
     export CLAUDE_CODE_MAX_CONTEXT_TOKENS=1000000
     claude
     ```
   - **Verifiable bill:** `$0 GET /v1/models` costs nothing (unauthenticated returns `401 missing_api_key`, also `$0`). Peak list `$0.2941` in / `$0.005882` cached / `$1.176` out per 1M tok, 50% off-peak outside weekday `09:00–12:00` & `14:00–18:00` UTC+8 plus weekends (group rate on top). Non-streaming calls carry body `usage.cost_usd`; Claude Code SSE streaming omits it — reconcile via Console → Usage CSV.

### Companion Quick-Reference Cards & Live Test Entries (EP0–EP5 实测入口)

Below the three core proofs, `#proofs` also carries three compact companion cards (same Pain → Source → Verifiable Bill structure, no fabricated invoices or fake customer quotes):

- **EP0 `Claude Opus 5.6` 3 pitfalls (`#proofEp0ClaudeOpus56`, model `claude-opus-5-6`):**
  1. `ccmax` 仅限客户端 — `Claude Max (ccmax)` keys work **only inside the Claude Code client**; raw SDK / HTTP calls are rejected (use e.g. `Claude Max Enterprise` for SDK/curl).
  2. `ANTHROPIC_BASE_URL` 不加 `/v1` — keep root `ANTHROPIC_BASE_URL="https://api.hop-base.com"` (trailing `/v1` hits `/v1/v1/messages` → 404; `~/.claude/settings.json` `env` overrides shell exports).
  3. `budget_tokens` 返 400 — adaptive thinking is always on (`effort: medium` default); legacy thinking budgets (`budget_tokens`) on always-on thinking Claude and disabling thinking return HTTP `400` (control depth via `output_config.effort`, `tool_choice: "auto"`). List price `$4` in / `$0.20` cached / `$20` out per 1M tok; non-streaming carries `usage.cost_usd`, SSE streaming reconciles via Usage CSV.
- **Nano Banana 3 4 坑速查 (`#proofNanoBanana3Pitfalls`, model `gemini-nano-banana-3`):**
  - Four `400` parameter traps: `mask`, `background: "transparent"`, `stream: true`, and over-cap `n` (`1K` `n ≤ 10`, `2K` `n ≤ 5`, `4K` `n ≤ 2`; range `1–10`).
  - Use OpenAI Images `POST /v1/images/generations` (`prompt`), not Gemini `:generateContent`; `/v1/images/edits` is `404` on `Gemini Official Direct (Enterprise)`.
  - Live-verified reference tiers `1K` $0.0336 / `2K` $0.0504 / `4K` $0.1134 (`8k` $0.3402 at `n ≤ 1` in feed); official **all-or-nothing** parallel generation (if any image fails, the whole request fails and is not billed); reconcile via `usage.cost_usd`.
- **Safe-polling repo & live self-check entries (`#proofSafePollingToolkitEntry`):**
  - [Seedance 2.5 client at 3c49967](https://github.com/detongz/seedance-2-5-safe-polling/tree/3c49967) · **36/36 offline checks passed** (34 client and compatibility checks, 2 documentation checks). The pending lock covers one host using the same state file. Missing IDs stop the client by default. Only use `--single-writer-recovery` with a single submitter.
  - Live tool entries (EP0–EP5 实测入口):
    - Nano Banana 3 batch calculator (`1–1000` images, `n ≤ 10/5/2` split): https://detongz.github.io/video-api-cost-calculator/#nano-banana-3-batch
    - DeepSeek V4.1 Flash live peak/off-peak clock (`PEAK 1x` / `OFF-PEAK 0.5x` UTC+8, DeepSeek official public time policy): https://detongz.github.io/video-api-cost-calculator/#deepseek-peak-clock
    - In-page $0 preflight: https://detongz.github.io/video-api-arena/#gatewayPreflight · Spotlight runners: https://detongz.github.io/video-api-arena/#spotlight
  - On Create account, enter your email and the six-digit verification code. Review the terms and check the box if you agree, then select Next. https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=video_api_arena

### Live Video Walkthroughs & Guides (2026-12-25)

- **EP0 YouTube (Claude Opus 5.6 in Claude Code):** https://youtu.be/mXMyoZBdILE
- **EP1 YouTube (Kling 4.5 vs Seedance 2.5 $1.10 → $2.20 fix):** https://youtu.be/dSJHotzgc0s
- **DEV.to Nano Banana 3 Batch Guide (1K images at $0.0336 each):** https://dev.to/hopbase_ai/nano-banana-3-api-batch-1k-images-at-00336-each-2dg4
- **Zenn Claude Code `settings.json` override (JA):** https://zenn.dev/detong_hopbase/articles/1f21a4dbd68a4b

---

## Two Modes

### Mode 1 — Keyless Side-by-Side Spec, Cost & Payload Comparator (No API Key Needed)
- Pick any **Model A vs Model B** across all 39 live video models (defaults to `kling-v4-5-preview` vs `kling-v4`), or jump in with 1-click presets (`Kling 4.5 Preview vs Kling 4.0`, `Seedance 2.5 vs Kling 4.5 Preview`, `Seedance 2.5 vs Kling 4.0`, `Seedance 2.5 vs Wan 3.0`, etc.).
- Enter a prompt, pick duration (`5s / 10s / 15s`), target resolution (`480p / 720p / 1080p` — with transparent tier mapping notes, e.g. `720p` → `480p` draft on `kling-v4-5-preview` which has no 720p tier), aspect ratio, and audio preference.
- Inspect side-by-side:
  - Exact matched pricing tier & official USD list rate
  - Transparent pre-run cost formula plus an explicit `usage.cost_usd` reconciliation reminder
  - Exact async submit & poll endpoints (`/v1/video/generate` + `/v1/video/tasks/{task_id}`, or Alibaba Wan/HappyHorse native `/api/v1/services/aigc/video-generation/video-synthesis` + `/api/v1/tasks/{task_id}`)
  - Copy a JSON payload or a cURL or Python 3 script. Both video scripts preview offline by default.
- Inspect the **2026-12-25 Spotlight** panel below the catalog for `gpt-image-2.6-flare`, `gpt-image-2.6-sunburst`, `gemini-nano-banana-3`, and `deepseek-v4.1-flash-1017-sg` payloads & runners, and use the **Claude Code HK/SG + $0 Preflight** panel at any time.
- Share exact matchups via URL query parameters (e.g. `?a=kling-v4-5-preview&b=kling-v4&sec=10&res=480p`).

#### Check an existing video without submitting another one

Open the [video comparison](https://detongz.github.io/video-api-arena/#resume-video), select the original model and save its script. Run it without arguments to preview the payload offline. For a lookup, set `HOPBASE_API_KEY` locally and replace `VERIFIED_ID` with the ID from your receipt.

| Action | cURL · one lookup | Python 3 · bounded polling |
| --- | --- | --- |
| Offline preview | `sh clip.sh` | `python3 clip.py` |
| Check the original task with GET only | `sh clip.sh --resume VERIFIED_ID` | `python3 clip.py --resume VERIFIED_ID` |

Each explicit `--submit` can create a new billable job. cURL prints the submit response for you to save. Python prints the ID and polls. Neither script reads an old shell `TASK_ID`. After a lost response, verify ownership in logs and Console before resuming. On a shared account even one recent match can belong to another user.

Use the [video task route](https://hop-base.com/en/docs/api-reference/video-task) for Seedance or Kling and the [native Wan route](https://hop-base.com/en/docs/media/bailian) for Wan. Count terminal `usage.cost_usd` once per unique task. A missing amount stays pending.

### Mode 2 — BYOK Blind A/B Arena Runner (Optional API Key)
- **Strict `sessionStorage`-only API key handling:** Your key is never written to `localStorage`, URL parameters, or logs, and is sent exclusively from your browser to `https://api.hop-base.com`.
- **$0 Key Verification:** **Verify Key (/v1/models)** calls read-only `GET /v1/models` at **$0** and reports whether Model A and Model B are inside your key's scope.
- **Anti-double-billing `localStorage` task resume:** Every in-flight `{task_id, model_id, submitted_at, status}` is persisted in `localStorage`. Refreshing or reopening the page resumes polling `GET /v1/video/tasks/{id}` (or `GET /api/v1/tasks/{id}`) instead of firing duplicate billable jobs.
- **Explicit Pre-Run Cost Confirmation Banner:** Shows exact models, endpoints, and estimated spend and requires manual confirmation before submitting real tasks.
- **Blind Evaluation & Scorecard Export:** Randomizes Left/Right candidate placement and hides model identities until you vote & click **Reveal Model Identities**, then lets you copy or download a clean **Markdown scorecard** with actual elapsed times, actual `usage.cost_usd` returned by the gateway, and a billing reconciliation note.

---

## Refreshing Live Model Pricing (`scripts/sync_models.py`)

Uses Python 3 standard library only (zero external dependencies):

```bash
# Refresh data/video-models.json AND update the pre-rendered static HTML catalog,
# spotlight rows, availability honesty notes, and date/count markers in index.html
python3 scripts/sync_models.py --update-html
```

All 39 video models and 4 spotlight models are pre-rendered in static HTML inside `index.html` so search engines, documentation crawlers, and no-JS environments read the full catalog verbatim. `unavailable_models` is computed dynamically from the fetched pricing feed: if `Seedance 2.6` or `Veo` is ever added upstream, the absence notice is dropped automatically instead of going stale.

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
node tests/test_frontend.js
```

The suite covers `sync_models.py` offline normalization, static HTML/JSON parity, link/disclosure rules, AST compilation of Python scripts and generated snippets, and **network-disabled mock execution** of video runners, spotlight runners, and the `$0` `/v1/models` preflight flow.

---

## Open-Source Gateway & Video Developer Toolkit

| Repo | Purpose |
| --- | --- |
| [**video-api-arena**](https://github.com/detongz/video-api-arena) ([Live App](https://detongz.github.io/video-api-arena/)) | Side-by-side spec/cost/payload comparator & BYOK blind A/B video runner (39 live video models, synced 2026-12-25) |
| [**seedance-2-5-safe-polling**](https://github.com/detongz/seedance-2-5-safe-polling) | Zero-dependency Seedance 2.5 safe-polling client preventing blind POST retries on timeouts (36 offline checks at 3c49967) |
| [**hopbase-api-skill**](https://github.com/detongz/hopbase-api-skill) ([Live Skill Page](https://detongz.github.io/hopbase-api-skill/)) | Installable `SKILL.md` + portable `plugin.json` + read-only env checker for Claude Code, Codex CLI, Cursor & OpenCode |
| [**video-api-cost-calculator**](https://github.com/detongz/video-api-cost-calculator) ([Live App](https://detongz.github.io/video-api-cost-calculator/)) | Monthly AI video budget estimator & zero-dep Python CLI |
| [**llm-gateway-429-bench**](https://github.com/detongz/llm-gateway-429-bench) | Zero-dep CLI to verify LLM gateway TTFT, SSE streaming & 429 failover |
| [**comfy-eval-bench**](https://github.com/detongz/comfy-eval-bench) | ComfyUI custom node, fixed-seed LoRA/ControlNet batch runner & pairwise blind-review board |

---

## Data Sources & Disclosure

- Official live pricing API: `https://api.hop-base.com/api/v1/models/pricing` ([pricing page](https://hop-base.com/pricing), live snapshot `2026-12-25`, `2026-12-25T00:58:06+08:00`)
- Verified API contracts: `https://hop-base.com/llms.txt` (doc `Last updated: 2026-12-17`, re-checked `2026-12-25`) and `https://hop-base.com/en/llms-full.txt` (checked `2026-12-25`)
- Claude Code manual setup reference: `https://hop-base.com/en/docs/tools/claude-code` (checked `2026-12-25`); HK/SG direct no-VPN root-URL behavior live-tested `2026-12-25`
- Partner / referral link (disclosed): https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=video_api_arena (backup link without UTM: https://api.hop-base.com/login?tab=register&inv=d8cb8ays) — I may earn a referral commission on eligible purchases through this partner link, at no extra cost to you (your pricing and official list prices are unchanged; no commission is earned merely from signup). Official pricing page without a referral code: https://hop-base.com/pricing (or use your existing account).
- Generation estimates exclude payment fees. [Check your top-up](https://hop-base.com/blog/ai-api-payment-methods-alipay-wechat-card) before comparing the final task cost with Usage.
- License: [MIT](LICENSE)
