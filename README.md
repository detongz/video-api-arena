# Video API Arena

**Live Web App:** https://detongz.github.io/video-api-arena/

A zero-build, dark-mode **AI Video API Comparator & BYOK Blind A/B Arena** covering all **38 live video generation models** across **ByteDance Seedance 2.5 / 2.0**, **Kuaishou Kling 4.0 / 3.0 / 2.6 / Avatar / Lip Sync**, **Alibaba Wan 3.0 & HappyHorse 1.1**, and **MiniMax Hailuo H3**.

Every model ID, billing unit, official USD list price tier, and async endpoint path is synced directly from the live HopBase pricing API (`https://api.hop-base.com/api/v1/models/pricing`) and verified against `https://hop-base.com/llms.txt` (`2026-12-17`). **Zero fabricated latency benchmarks or synthetic sample videos.**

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

## Open-Source Gateway & Video Tooling Suite

| Repo | Purpose |
| --- | --- |
| [**video-api-arena**](https://github.com/detongz/video-api-arena) ([Live App](https://detongz.github.io/video-api-arena/)) | Side-by-side spec/cost/payload comparator & BYOK blind A/B video runner (38 live models) |
| [**video-api-cost-calculator**](https://github.com/detongz/video-api-cost-calculator) ([Live App](https://detongz.github.io/video-api-cost-calculator/)) | Monthly AI video budget estimator & zero-dep Python CLI (38 live models) |
| [**hopbase-api-skill**](https://github.com/detongz/hopbase-api-skill) | Installable `SKILL.md` for Claude Code, Codex CLI, Cursor & OpenCode |
| [**llm-gateway-429-bench**](https://github.com/detongz/llm-gateway-429-bench) | Zero-dep CLI to verify LLM gateway TTFT, SSE streaming & 429 failover |

---

## Data Sources & Disclosure

- Official live pricing API: `https://api.hop-base.com/api/v1/models/pricing` ([pricing page](https://hop-base.com/pricing))
- Verified API contract: `https://hop-base.com/llms.txt` (`2026-12-17`)
- Partner / referral link (disclosed): https://hop-base.com/?inv=d8cb8ays (maintainers may receive referral credit if you sign up via this link; official pricing is always public at https://hop-base.com/pricing).
- License: [MIT](LICENSE)
