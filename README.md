# Video API Arena

**Live Web App:** https://detongz.github.io/video-api-arena/

A zero-build, dark-mode **AI Video API Comparator & BYOK Blind A/B Arena** covering all **38 live video generation models** across **ByteDance Seedance 2.5 / 2.0**, **Kuaishou Kling 4.0 / 3.0 / 2.6 / Avatar / Lip Sync**, **Alibaba Wan 3.0 & HappyHorse 1.1**, and **MiniMax Hailuo H3**.

Every model ID, billing unit, official USD list price tier, and async endpoint path is synced directly from the live HopBase pricing API (`https://api.hop-base.com/api/v1/models/pricing`) — **verified snapshot: `2026-12-21` (UTC)** — against the API contract at `https://hop-base.com/llms.txt`. **Zero fabricated latency benchmarks, win rates, or synthetic sample videos.**

---

## Live Verified Pricing Snapshot (`2026-12-21`, 38 Models)

Source: `GET https://api.hop-base.com/api/v1/models/pricing` (no auth required). Token-billed Seedance models charge per **1M output video tokens** (lower per-token unit rate at 4K reflects higher token count per second — verify actual spend via `usage.cost_usd` in the terminal task response). Per-second models charge per **output second**.

### ByteDance Seedance (12 models)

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

### Kuaishou Kling (15 models)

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

For monthly volume budgeting and interactive per-clip cost curves, jump straight to [**video-api-cost-calculator**](https://detongz.github.io/video-api-cost-calculator/) ([GitHub repo](https://github.com/detongz/video-api-cost-calculator)).

---

## Two Modes

### Mode 1 — Keyless Side-by-Side Spec, Cost & Payload Comparator (No API Key Needed)
- Pick any **Model A vs Model B** across all 38 live video models (defaults to `dreamina-seedance-2-5-260628` vs `kling-v4`), or jump in with 1-click presets (`Seedance 2.5 vs Wan 3.0`, `Kling 4.0 vs Kling 4.0 Flash`, `Seedance 2.5 vs Hailuo H3`, etc.).
- Enter a prompt, pick duration (`5s / 10s / 15s`), target resolution (`720p / 1080p`), aspect ratio, and audio preference.
- Inspect side-by-side:
  - Exact matched pricing tier & official USD list rate
  - Transparent pre-run cost formula (exact `seconds × rate` for per-second models; published `~309k tok / 15s` benchmark for 480p/720p Seedance; transparent `usage.completion_tokens / 1M × rate` without fabricated multipliers for 1080p/4K Seedance)
  - Exact async submit & poll endpoints (`/v1/video/generate` + `/v1/video/tasks/{task_id}`, or Alibaba Wan/HappyHorse native `/api/v1/services/aigc/video-generation/video-synthesis` + `/api/v1/tasks/{task_id}`)
  - Copy-ready **JSON request body**, **cURL (Submit + Poll)**, and **Python 3 stdlib Async Runner**
- Share exact matchups via URL query parameters (e.g. `?a=dreamina-seedance-2-5-260628&b=kling-v4&sec=10&res=1080p`).

### Mode 2 — BYOK Blind A/B Arena Runner (Optional API Key)
- **Strict `sessionStorage`-only API key handling:** Your key is never written to `localStorage`, URL parameters, or logs, and is sent exclusively from your browser to `https://api.hop-base.com`.
- **Anti-double-billing `localStorage` task resume:** Every in-flight `{task_id, model_id, submitted_at, status}` is persisted in `localStorage`. Refreshing or reopening the page resumes polling `GET /v1/video/tasks/{id}` (or `GET /api/v1/tasks/{id}`) instead of firing duplicate billable jobs.
- **Explicit Pre-Run Cost Confirmation Banner:** Shows exact models, endpoints, and estimated spend and requires manual confirmation before submitting real tasks.
- **Blind Evaluation & Scorecard Export:** Randomizes Left/Right candidate placement and hides model identities until you vote & click **Reveal Model Identities**, then lets you copy or download a clean **Markdown scorecard** with actual elapsed times and actual `usage.cost_usd` returned by the gateway.

---

## Refreshing Live Model Pricing (`scripts/sync_models.py`)

Uses Python 3 standard library only (zero external dependencies):

```bash
# Refresh data/video-models.json AND update the pre-rendered static HTML catalog in index.html
python3 scripts/sync_models.py --update-html
```

All 38 models are pre-rendered in static HTML inside `index.html` so search engines, documentation crawlers, and no-JS environments read the full catalog verbatim.

---

## Open-Source Gateway & Video Developer Toolkit

| Repo | Purpose |
| --- | --- |
| [**video-api-arena**](https://github.com/detongz/video-api-arena) ([Live App](https://detongz.github.io/video-api-arena/)) | Side-by-side spec/cost/payload comparator & BYOK blind A/B video runner (38 live models) |
| [**video-api-cost-calculator**](https://github.com/detongz/video-api-cost-calculator) ([Live App](https://detongz.github.io/video-api-cost-calculator/)) | Monthly AI video budget estimator & zero-dep Python CLI (38 live models) |
| [**hopbase-api-skill**](https://github.com/detongz/hopbase-api-skill) | Installable `SKILL.md` + portable `plugin.json` for Claude Code, Codex CLI, Cursor & OpenCode |
| [**llm-gateway-429-bench**](https://github.com/detongz/llm-gateway-429-bench) | Zero-dep CLI to verify LLM gateway TTFT, SSE streaming & 429 failover |
| [**comfy-eval-bench**](https://github.com/detongz/comfy-eval-bench) | ComfyUI custom node, fixed-seed LoRA/ControlNet batch runner & pairwise blind-review board |

---

## Data Sources & Disclosure

- Official live pricing API: `https://api.hop-base.com/api/v1/models/pricing` ([pricing page](https://hop-base.com/pricing), snapshot `2026-12-21`)
- Verified API contract: `https://hop-base.com/llms.txt` (`2026-12-17`)
- Partner / referral link (disclosed): https://api.hop-base.com/login?inv=d8cb8ays&utm_source=github&utm_medium=readme&utm_campaign=github_tools_oss&utm_content=video_api_arena (if you sign up via this link, the maintainer may earn a referral commission or credit from HopBase at no extra cost to you; your pricing and official list prices are unchanged. Standard sign-in without a referral code: https://api.hop-base.com/login, or use your existing account).
- Minimum top-up vs. generation charges: Cost estimates and BYOK runs count **generation charges only** and exclude deposits and card fees. If existing balance or approved test credits do not cover a task, self-paid top-ups showed a **$10 minimum deposit** in a Dec 23, 2026 card checkout preview (**$0.67** card fee, or **$10.67** charged for **$10** in credit). Amounts and payment methods vary by account; check the [live top-up page](https://api.hop-base.com/plugins/payment-epay/recharge) before paying.
- License: [MIT](LICENSE)
