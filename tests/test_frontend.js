"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const REPO_ROOT = path.resolve(__dirname, "..");
const HTML_PATH = path.join(REPO_ROOT, "index.html");

function decodeEntities(s) {
  return String(s)
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'");
}

function stripTags(s) {
  return decodeEntities(String(s).replace(/<[^>]*>/g, ""));
}

class MockClassList {
  constructor(initial) {
    this.set = new Set(initial || []);
  }
  add(...cls) { cls.forEach((c) => this.set.add(c)); }
  remove(...cls) { cls.forEach((c) => this.set.delete(c)); }
  contains(c) { return this.set.has(c); }
  toggle(c, force) {
    const want = force === undefined ? !this.set.has(c) : Boolean(force);
    if (want) this.set.add(c); else this.set.delete(c);
    return want;
  }
}

class MockElement {
  constructor(id) {
    this.id = id || "";
    this._innerHTML = "";
    this.textContent = "";
    this.value = "";
    this.checked = false;
    this.disabled = false;
    this.style = {};
    this.dataset = {};
    this.classList = new MockClassList([]);
    this._listeners = {};
    this._attrs = {};
  }
  setAttribute(k, v) { this._attrs[k] = String(v); }
  getAttribute(k) { return Object.prototype.hasOwnProperty.call(this._attrs, k) ? this._attrs[k] : null; }
  removeAttribute(k) { delete this._attrs[k]; }
  get innerHTML() { return this._innerHTML; }
  set innerHTML(v) { this._innerHTML = String(v); }
  addEventListener(type, fn) {
    (this._listeners[type] = this._listeners[type] || []).push(fn);
  }
  removeEventListener() {}
  async dispatch(type, eventObj) {
    const list = this._listeners[type] || [];
    for (const fn of list) {
      await fn(eventObj || { target: this, preventDefault() {} });
    }
  }
  click() { return this.dispatch("click"); }
  querySelectorAll() { return []; }
  querySelector() { return null; }
  appendChild() {}
  remove() {}
  scrollIntoView() {}
}

function createStorage() {
  const map = new Map();
  const writes = [];
  return {
    map,
    writes,
    getItem(k) { return map.has(k) ? map.get(k) : null; },
    setItem(k, v) { map.set(String(k), String(v)); writes.push([String(k), String(v)]); },
    removeItem(k) { map.delete(String(k)); },
    clear() { map.clear(); },
  };
}

function createSandbox(html, options) {
  const opts = options || {};
  const byId = {};
  const openTagRe = /<([a-zA-Z0-9]+)\b([^>]*\bid="([^"]+)"[^>]*)>/g;
  const voidTags = new Set(["input", "img", "meta", "link", "br", "hr"]);
  let m;
  while ((m = openTagRe.exec(html)) !== null) {
    const tag = m[1];
    const tagLower = tag.toLowerCase();
    const attrs = m[2] || "";
    const id = m[3];
    if (byId[id]) continue;
    const openEnd = m.index + m[0].length;
    let inner = "";
    if (!voidTags.has(tagLower)) {
      const closeIdx = html.indexOf("</" + tag + ">", openEnd);
      if (closeIdx !== -1) inner = html.slice(openEnd, closeIdx);
    }
    const el = new MockElement(id);
    const valMatch = attrs.match(/\bvalue="([^"]*)"/);
    const clsMatch = attrs.match(/\bclass="([^"]*)"/);
    if (clsMatch) el.classList = new MockClassList(clsMatch[1].split(/\s+/).filter(Boolean));
    if (valMatch) el.value = decodeEntities(valMatch[1]);
    if (tagLower === "textarea" && inner) el.value = decodeEntities(inner.trim());
    if (tagLower === "select" && inner) {
      const selOpt = inner.match(/<option[^>]*value="([^"]*)"[^>]*selected[^>]*>/);
      const firstOpt = inner.match(/<option[^>]*value="([^"]*)"[^>]*>/);
      if (selOpt) el.value = selOpt[1];
      else if (firstOpt && !valMatch) el.value = firstOpt[1];
    }
    if (/\bchecked\b/.test(attrs)) el.checked = true;
    el.innerHTML = inner;
    el.textContent = (tagLower === "script" || tagLower === "style") ? inner : stripTags(inner);
    byId[id] = el;
  }

  const sessionStorage = createStorage();
  const localStorage = createStorage();
  if (opts.initialLocalStorage) {
    for (const [k, v] of Object.entries(opts.initialLocalStorage)) {
      localStorage.setItem(k, v);
    }
  }
  if (opts.initialSessionStorage) {
    for (const [k, v] of Object.entries(opts.initialSessionStorage)) {
      sessionStorage.setItem(k, v);
    }
  }
  const fetchCalls = [];
  const fetchState = {
    models: [
      "kling-v4-5-preview",
      "kling-v4",
      "claude-sonnet-5-6",
      "deepseek-v4.1-flash-1017-sg",
    ],
    failStatus: null,
    customHandler: null,
  };

  async function mockFetch(url, optsArg) {
    const method = (optsArg && optsArg.method) || "GET";
    fetchCalls.push({ url, method, headers: (optsArg && optsArg.headers) || {}, body: (optsArg && optsArg.body) || null });
    if (fetchState.customHandler) {
      return await fetchState.customHandler(url, optsArg);
    }
    if (url !== "https://api.hop-base.com/v1/models") {
      throw new Error("Mock network rejected unexpected URL: " + url);
    }
    if (method !== "GET") {
      throw new Error("Preflight must only use GET, got " + method);
    }
    if (fetchState.failStatus) {
      return {
        ok: false,
        status: fetchState.failStatus,
        json: async () => ({ error: { code: "invalid_api_key", message: "mock invalid key" } }),
        text: async () => '{"error":{"code":"invalid_api_key"}}',
      };
    }
    return {
      ok: true,
      status: 200,
      json: async () => ({ object: "list", data: fetchState.models.map((id) => ({ id, object: "model" })) }),
      text: async () => "",
    };
  }

  const windowObj = {
    location: { pathname: "/video-api-arena/", search: "", href: "https://detongz.github.io/video-api-arena/" },
    history: { replaceState() {}, pushState() {} },
    scrollTo() {},
    confirm() { return true; },
    addEventListener() {},
  };
  windowObj.window = windowObj;

  const documentObj = {
    getElementById(id) {
      if (!byId[id]) byId[id] = new MockElement(id);
      return byId[id];
    },
    querySelectorAll() { return []; },
    querySelector() { return null; },
    createElement(tag) { return new MockElement(tag); },
    execCommand() { return true; },
    body: new MockElement("body"),
  };

  const sandbox = {
    window: windowObj,
    document: documentObj,
    sessionStorage,
    localStorage,
    fetch: mockFetch,
    navigator: { clipboard: { writeText: async () => {} } },
    URLSearchParams,
    console: { log() {}, warn() {}, error() {} },
    setTimeout: () => 1,
    clearTimeout: () => {},
    setInterval: () => 1,
    clearInterval: () => {},
  };
  sandbox.globalThis = sandbox;
  return { sandbox, byId, sessionStorage, localStorage, fetchCalls, fetchState, windowObj };
}

function loadArena(options) {
  const html = fs.readFileSync(HTML_PATH, "utf8");
  const scriptMatch = html.match(/<script>\s*([\s\S]*?)<\/script>/);
  assert(scriptMatch, "Inline IIFE script block not found in index.html");
  const jsCode = scriptMatch[1];
  new vm.Script(jsCode, { filename: "index.html:inline.js" });
  const ctxObj = createSandbox(html, options);
  vm.createContext(ctxObj.sandbox);
  vm.runInContext(jsCode, ctxObj.sandbox, { filename: "index.html:inline.js" });
  const api = ctxObj.windowObj.__ARENA_TEST__;
  assert(api, "window.__ARENA_TEST__ was not exposed");
  return Object.assign({ api, jsCode }, ctxObj);
}

async function runTests() {
  const env = loadArena();
  const { api, byId, sessionStorage, localStorage, fetchCalls, fetchState } = env;

  assert.strictEqual(api.CATALOG.models.length, 39, "Expected 39 video models");
  assert.strictEqual(api.CATALOG.model_count, 39);
  assert.strictEqual(api.state.a, "kling-v4-5-preview");
  assert.strictEqual(api.state.b, "kling-v4");
  assert(byId.compareCardA.innerHTML.includes("usage.cost_usd"), "Compare card A missing usage.cost_usd reminder");
  assert(byId.compareCardB.innerHTML.includes("usage.cost_usd"), "Compare card B missing usage.cost_usd reminder");
  assert(byId.preflightPySnippet.textContent.includes("https://api.hop-base.com/v1/models"));

  const k45 = api.BY_ID["kling-v4-5-preview"];
  assert(k45, "kling-v4-5-preview missing from catalog");
  const spec720 = api.resolveSpec(k45, "720p", false, 10, null);
  assert.strictEqual(spec720.effectiveRes, "480p");
  assert(spec720.resMappedNote.includes("480p"));
  assert(spec720.tier.startsWith("480p_"));
  assert(Math.abs(spec720.estUsd - 10 * spec720.rate) < 1e-9);
  const spec480 = api.resolveSpec(k45, "480p", true, 10, null);
  assert(Math.abs(spec480.rate - 0.05882352941176471) < 1e-12);
  const spec1080 = api.resolveSpec(k45, "1080p", false, 10, null);
  assert(Math.abs(spec1080.rate - 0.22058823529411764) < 1e-12);
  assert.strictEqual(k45.duration_min, 3);
  assert.strictEqual(k45.duration_max, 45);

  for (const m of api.CATALOG.models) {
    for (const res of ["480p", "720p", "1080p"]) {
      for (const audio of [false, true]) {
        const spec = api.resolveSpec(m, res, audio, 10, null);
        assert(Object.prototype.hasOwnProperty.call(m.rates, spec.tier), "Tier not in rates for " + m.id + ": " + spec.tier);
        assert.strictEqual(spec.rate, m.rates[spec.tier]);
        const payload = api.buildPayload(m, spec, "test prompt", "16:9", audio);
        assert.strictEqual(payload.model, m.id);
        const py = api.buildPython(m, payload);
        assert(py.includes("usage.get(\"cost_usd\")") || py.includes("usage.get('cost_usd')") || py.includes('usage.get("cost_usd")'), "Python snippet missing usage.cost_usd for " + m.id);
        assert(py.includes("usage.cost_usd"));
        const curl = api.buildCurl(m, payload);
        assert(curl.includes("https://api.hop-base.com" + m.submit_endpoint));
        assert(curl.includes("usage.cost_usd"));
      }
    }
  }

  assert.strictEqual(api.RELATED_MODELS.length, 4);
  const relatedIds = api.RELATED_MODELS.map((m) => m.id).sort();
  assert.strictEqual(JSON.stringify(relatedIds), JSON.stringify([
    "deepseek-v4.1-flash-1017-sg",
    "gemini-nano-banana-3",
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
  ]));
  for (const rm of api.RELATED_MODELS) {
    const payload = api.buildSpotlightPayload(rm, "test image or chat prompt");
    const py = api.buildSpotlightPython(rm, payload);
    assert(py.includes("usage.cost_usd"), "Spotlight Python missing usage.cost_usd for " + rm.id);
    api.renderSpotlightDetail(rm.id);
    assert(byId.spotlightDetail.innerHTML.includes("usage.cost_usd"));
    assert(byId.spotlightDetail.innerHTML.includes(rm.id));
    if (rm.protocol === "openai_image") {
      assert.strictEqual(payload.size, "1024x1024");
      assert(!("response_format" in payload), "GPT Image payload must omit response_format");
    } else if (rm.protocol === "gemini_image") {
      assert.strictEqual(payload.size, "1K");
    } else {
      assert.strictEqual(payload.stream, false);
      assert.strictEqual(payload.model, "deepseek-v4.1-flash-1017-sg");
    }
  }

  byId.preflightKeyInput.value = "sk-mock-secret-12345";
  await api.runZeroCostPreflight();
  assert.strictEqual(fetchCalls.length, 1, "Preflight must make exactly one fetch call");
  assert.strictEqual(fetchCalls[0].url, "https://api.hop-base.com/v1/models");
  assert.strictEqual(fetchCalls[0].method, "GET");
  assert.strictEqual(fetchCalls[0].headers.Authorization, "Bearer sk-mock-secret-12345");
  assert.strictEqual(sessionStorage.getItem("hopbase_arena_api_key"), "sk-mock-secret-12345");
  for (const v of localStorage.map.values()) {
    assert(!String(v).includes("sk-mock-secret-12345"), "API key leaked into localStorage");
  }
  assert(!byId.preflightResult.innerHTML.includes("sk-mock-secret-12345"), "API key leaked into preflightResult HTML");
  assert(!byId.preflightStatus.innerHTML.includes("sk-mock-secret-12345"), "API key leaked into preflightStatus HTML");
  assert(byId.preflightStatus.innerHTML.includes("$0"), "Preflight status must state $0 cost");
  assert(byId.preflightResult.innerHTML.includes("usage.cost_usd"));
  assert(byId.preflightResult.innerHTML.includes("Seedance 2.6"));
  assert(byId.preflightResult.innerHTML.includes("Veo"));
  assert(byId.preflightResult.innerHTML.includes("In key scope"));
  assert(byId.preflightResult.innerHTML.includes("Not in key scope"));

  fetchState.failStatus = 401;
  await api.runZeroCostPreflight();
  assert(byId.preflightStatus.innerHTML.includes("401"), "401 preflight failure should surface HTTP status");
  assert(byId.preflightStatus.innerHTML.includes("$0"), "Even failed preflight must state $0 spent");

  const fakeRun = {
    run_id: "r1",
    created_at: "2026-12-25T00:00:00+08:00",
    prompt: "p",
    sec: 5,
    res: "1080p",
    ratio: "16:9",
    audio: false,
    blind: false,
    revealed: true,
    vote: "left",
    notes: "ok",
    slots: {
      left: { name: "Kling 4.5 Preview", model_id: "kling-v4-5-preview", status: "completed", submitted_at: 1, completed_at: 5001, actual_cost_usd: 1.1029, est_usd: 1.1029, tier: "1080p_silent_noref", task_id: "t1" },
      right: { name: "Kling 4.0", model_id: "kling-v4", status: "failed", submitted_at: 1, completed_at: 4001, actual_cost_usd: 0, est_usd: 2.2059, tier: "1080p_silent_noref", task_id: "t2" },
    },
  };
  const md = api.buildMarkdownScorecard(fakeRun);
  assert(md.includes("usage.cost_usd"));

  assert.deepStrictEqual(Array.from(api.ATTRIBUTION_KEYS), ["utm_source", "utm_medium", "utm_campaign", "utm_content", "idea", "hook"]);
  assert.strictEqual(api.FIRST_TOUCH_STORAGE_KEY, "first_touch");
  assert.strictEqual(api.CTA_CANONICAL_URL, "https://api.hop-base.com/login?tab=register&inv=d8cb8ays&utm_source=github_pages&utm_medium=tool&utm_campaign=video_api_arena");

  const ftStore = createStorage();
  const first = api.resolveFirstTouch("?utm_source=twitter&utm_medium=social&utm_campaign=launch&idea=vid&hook=cheap", ftStore);
  assert.strictEqual(first.utm_source, "twitter");
  assert.strictEqual(first.utm_content, "unknown");
  assert.strictEqual(first.idea, "vid");
  assert(ftStore.getItem("first_touch"), "first_touch must be persisted to localStorage");

  const second = api.resolveFirstTouch("?utm_source=google&utm_medium=cpc", ftStore);
  assert.strictEqual(second.utm_source, "twitter", "first_touch must not be overwritten by later URL params");
  assert.strictEqual(second.utm_medium, "social", "first_touch must not be overwritten by later URL params");
  assert.strictEqual(ftStore.writes.length, 1, "localStorage first_touch must be written exactly once");

  const emptyStore = createStorage();
  const anon = api.resolveFirstTouch("", emptyStore);
  for (const k of api.ATTRIBUTION_KEYS) {
    assert.strictEqual(anon[k], "unknown", "Missing param " + k + " must default to unknown");
  }
  assert.strictEqual(api.buildCtaHref(anon), api.CTA_CANONICAL_URL, "No-param CTA href must equal canonical URL");

  const badStore = createStorage();
  badStore.setItem("first_touch", "{not-valid-json");
  const recovered = api.resolveFirstTouch("?utm_source=devto", badStore);
  assert.strictEqual(recovered.utm_source, "devto", "Corrupted stored JSON must recover from current URL params");

  const trimmed = api.parseAttributionFromSearch("?utm_source=%20%20abc%20%20&utm_campaign=" + "x".repeat(250));
  assert.strictEqual(trimmed.utm_source, "abc");
  assert.strictEqual(trimmed.utm_campaign.length, 200);

  const dynHref = api.buildCtaHref(first);
  const dynParams = new URLSearchParams(dynHref.split("?")[1]);
  assert(dynHref.startsWith(api.CTA_CANONICAL_URL.split("?")[0] + "?tab=register&inv=d8cb8ays&"));
  assert.strictEqual(dynParams.get("tab"), "register");
  assert.strictEqual(dynParams.get("inv"), "d8cb8ays");
  assert.strictEqual(dynParams.get("utm_source"), "twitter");
  assert.strictEqual(dynParams.get("utm_medium"), "social");
  assert.strictEqual(dynParams.get("utm_campaign"), "launch");
  assert.strictEqual(dynParams.get("idea"), "vid");
  assert.strictEqual(dynParams.get("hook"), "cheap");
  assert(!dynParams.has("utm_content"), "unknown utm_content should not be appended");
  const badHomeInv = "hop-base.com" + "/?inv=";
  const badDblLogin = "/" + "/login";
  assert(!dynHref.includes(badHomeInv), "CTA href must never use homepage inv link");
  assert(!dynHref.includes(badDblLogin), "CTA href must never contain double-slash login");

  function makeAnchor(href, extraAttrs) {
    const attrs = Object.assign({ href: href }, extraAttrs || {});
    return {
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(attrs, k) ? attrs[k] : null; },
      setAttribute(k, v) { attrs[k] = String(v); },
    };
  }
  const ctaNode = makeAnchor(api.CTA_CANONICAL_URL, { "data-cta": "referral", rel: "sponsored noopener" });
  const cleanNode = makeAnchor("https://api.hop-base.com/login", { "data-clean-link": "1", rel: "noopener" });
  env.sandbox.document.querySelectorAll = (sel) => (String(sel).includes("api.hop-base.com/login") ? [ctaNode, cleanNode] : []);
  const updatedCount = api.updateCtaLinks(first);
  assert.strictEqual(updatedCount, 1, "updateCtaLinks must update only referral CTA links");
  assert.strictEqual(ctaNode.getAttribute("href"), dynHref, "Referral CTA must receive first_touch href");
  assert(ctaNode.getAttribute("href").includes("inv=d8cb8ays"));
  assert(ctaNode.getAttribute("href").includes("tab=register"));
  assert.strictEqual(cleanNode.getAttribute("href"), "https://api.hop-base.com/login", "Clean disclosure link must stay untouched");

  const copiedProofTexts = [];
  env.sandbox.navigator.clipboard.writeText = async (t) => { copiedProofTexts.push(String(t)); };
  assert(byId.claudeDsSgSnippet.textContent.includes('ANTHROPIC_BASE_URL="https://api.hop-base.com"'));
  assert(!byId.claudeDsSgSnippet.textContent.includes('ANTHROPIC_BASE_URL="https://api.hop-base.com/v1"'));
  assert(byId.claudeDsSgSnippet.textContent.includes("https://api.hop-base.com/v1/models"));
  assert(byId.claudeDsSgSnippet.textContent.includes("deepseek-v4.1-flash-1017-sg"));
  assert(byId.gptImage26Snippet.textContent.includes('"model":"gpt-image-2.6-flare"'));
  assert(byId.gptImage26Snippet.textContent.includes("cost_usd"));
  assert(byId.safePollVerifySnippet.textContent.includes("https://github.com/detongz/seedance-2-5-safe-polling.git"));
  await byId.copyClaudeDsSgBtn.click();
  await byId.copyGptImage26Btn.click();
  await byId.copySafePollVerifyBtn.click();
  assert.strictEqual(copiedProofTexts.length, 3, "Each core proof copy button must copy its snippet once");
  assert(copiedProofTexts[0].includes('ANTHROPIC_BASE_URL="https://api.hop-base.com"'));
  assert(copiedProofTexts[0].includes("https://api.hop-base.com/v1/models"));
  assert(copiedProofTexts[1].includes("gpt-image-2.6-flare") && copiedProofTexts[1].includes("cost_usd"));
  assert(copiedProofTexts[2].includes("seedance-2-5-safe-polling"));

  assert(byId.opus56SafeSnippet.textContent.includes('"model":"claude-opus-5-6"'));
  assert(byId.opus56SafeSnippet.textContent.includes('"output_config":{"effort":"medium"}'));
  assert(!byId.opus56SafeSnippet.textContent.includes("budget_tokens"), "Safe Opus 5.6 cURL must omit budget_tokens");
  assert(byId.banana3PitfallsSnippet.textContent.includes('"model":"gemini-nano-banana-3"'));
  assert(!byId.banana3PitfallsSnippet.textContent.includes("mask"));
  assert(!byId.banana3PitfallsSnippet.textContent.includes("stream"));
  assert(byId.safePollingEntrySnippet.textContent.includes("https://github.com/detongz/seedance-2-5-safe-polling.git"));
  assert(byId.safePollingEntrySnippet.textContent.includes("unittest discover"));
  const fetchCountBeforeCompanionCopy = fetchCalls.length;
  await byId.copyOpus56Btn.click();
  await byId.copyBanana3PitfallsBtn.click();
  await byId.copySafePollingEntryBtn.click();
  assert.strictEqual(copiedProofTexts.length, 6, "Each companion card copy button must copy its snippet once");
  assert(copiedProofTexts[3].includes("claude-opus-5-6") && !copiedProofTexts[3].includes("budget_tokens"));
  assert(copiedProofTexts[4].includes("gemini-nano-banana-3") && copiedProofTexts[4].includes("/v1/images/generations"));
  assert(copiedProofTexts[5].includes("seedance-2-5-safe-polling.git"));
  assert.strictEqual(fetchCalls.length, fetchCountBeforeCompanionCopy, "Proof copy buttons must never trigger network calls");

  // Seedance nested poll extraction (task.status, task.outputs, task.usage.completion_tokens, root usage.cost_usd)
  const sdPoll = api.extractPollInfo(
    {
      task: {
        id: "vt_nested_1",
        status: "completed",
        outputs: ["https://cdn.example.com/sd_nested.mp4"],
        usage: { completion_tokens: 108000 },
      },
      usage: { cost_usd: 0.8667, cost: 5.89356, currency: "CNY" },
    },
    "seedance"
  );
  assert.strictEqual(sdPoll.status, "completed");
  assert.strictEqual(sdPoll.videoUrl, "https://cdn.example.com/sd_nested.mp4");
  assert.strictEqual(sdPoll.actualCost, 0.8667);
  assert.strictEqual(sdPoll.compTokens, 108000);

  // Mode 2 ambiguous submit (timeout / 503 / 200 without task_id) -> persistent needs_verification, NOT failed/$0, survives reload
  sessionStorage.setItem("hopbase_arena_api_key", "sk-mock-arena-key");
  byId.blindToggle.checked = false;
  byId.confirmSpendCheck.checked = true;
  let postIdx = 0;
  fetchState.customHandler = async (url, optsArg) => {
    const method = (optsArg && optsArg.method) || "GET";
    if (method === "POST") {
      postIdx += 1;
      if (postIdx === 1) {
        // Simulate 503 upstream ambiguous error on left slot
        return { ok: false, status: 503, json: async () => ({ error: { code: "service_unavailable", message: "Upstream 503" } }), text: async () => "" };
      }
      // Simulate 200 without task_id on right slot
      return { ok: true, status: 200, json: async () => ({ ok: true }), text: async () => "" };
    }
    if (method === "GET" && url.includes("/v1/video/tasks/vt_verified_left")) {
      return {
        ok: true,
        status: 200,
        json: async () => ({ task: { id: "vt_verified_left", status: "completed", outputs: ["https://cdn.example.com/v.mp4"] }, usage: { cost_usd: 1.1029 } }),
        text: async () => "",
      };
    }
    throw new Error("Unexpected mock fetch: " + method + " " + url);
  };
  await api.startArenaRun();
  const ambRun = api.state.runs[0];
  assert.strictEqual(ambRun.slots.left.status, "needs_verification", "503 submit must be needs_verification, not failed");
  assert.strictEqual(ambRun.slots.left.actual_cost_usd, null, "Ambiguous submit must never default to $0");
  assert.strictEqual(ambRun.slots.left.completed_at, null);
  assert.strictEqual(ambRun.slots.right.status, "needs_verification", "200 without task_id must be needs_verification");
  assert.strictEqual(ambRun.slots.right.actual_cost_usd, null);
  assert.strictEqual(byId.runArenaBtn.disabled, true, "Run button must stay disabled while needs_verification exists");
  assert(byId.resumeBanner.innerHTML.includes("Pending") || byId.resumeBanner.innerHTML.includes("pending verification"));
  assert(api.buildMarkdownScorecard(ambRun).includes("Pending (verify in Console)"));

  // Reload simulation: persisted needs_verification + interrupted mid-POST submitting slot survive reload without auto-POST
  const persistedRuns = JSON.parse(localStorage.getItem("hopbase_arena_runs_v1"));
  persistedRuns[0].slots.right.status = "submitting";
  persistedRuns[0].slots.right.task_id = null;
  const reloaded = loadArena({
    initialLocalStorage: { hopbase_arena_runs_v1: JSON.stringify(persistedRuns) },
    initialSessionStorage: { hopbase_arena_api_key: "sk-mock-arena-key" },
  });
  assert.strictEqual(reloaded.fetchCalls.length, 0, "Reload must not auto-POST or poll unknown tasks");
  const rRun = reloaded.api.state.runs[0];
  assert.strictEqual(rRun.slots.left.status, "needs_verification");
  assert.strictEqual(rRun.slots.right.status, "needs_verification", "Interrupted mid-POST submitting slot must upgrade to needs_verification on reload");
  assert.strictEqual(reloaded.byId.runArenaBtn.disabled, true);
  assert.strictEqual(reloaded.api.attachVerifiedTaskId("left", "   "), false, "Empty verified task_id must be rejected");

  // Safe exit: mark both slots verified manually in Console -> unlocks new run without faking $0
  assert.strictEqual(reloaded.api.markSlotVerifiedInConsole("left"), true);
  assert.strictEqual(reloaded.api.markSlotVerifiedInConsole("right"), true);
  assert.strictEqual(rRun.slots.left.status, "verified_manual");
  assert.strictEqual(rRun.slots.left.actual_cost_usd, null);
  reloaded.byId.confirmSpendCheck.checked = true;
  reloaded.api.state.a = "kling-v4-5-preview";
  reloaded.api.state.b = "kling-v4";
  // Trigger update via confirm check change
  await reloaded.byId.confirmSpendCheck.dispatch("change");
  assert.strictEqual(reloaded.byId.runArenaBtn.disabled, false, "Safe console verification exit must unlock new matchup");

  // Test AbortError timeout + definite 400 rejection + attachVerifiedTaskId ($0 GET resume, 0 POSTs)
  const env2 = loadArena({
    initialSessionStorage: { hopbase_arena_api_key: "sk-mock-arena-key" },
  });
  env2.byId.blindToggle.checked = false;
  env2.byId.confirmSpendCheck.checked = true;
  let postIdx2 = 0;
  env2.fetchState.customHandler = async (url, optsArg) => {
    const method = (optsArg && optsArg.method) || "GET";
    if (method === "POST") {
      postIdx2 += 1;
      if (postIdx2 === 1) {
        const abortErr = new Error("aborted");
        abortErr.name = "AbortError";
        throw abortErr;
      }
      return { ok: false, status: 400, json: async () => ({ error: { code: "invalid_request", message: "Bad param" } }), text: async () => "" };
    }
    if (method === "GET" && url.includes("/v1/video/tasks/vt_verified_left")) {
      return {
        ok: true,
        status: 200,
        json: async () => ({ task: { id: "vt_verified_left", status: "completed", outputs: ["https://cdn.example.com/v.mp4"] }, usage: { cost_usd: 1.1029 } }),
        text: async () => "",
      };
    }
    throw new Error("Unexpected mock fetch in env2: " + method + " " + url);
  };
  await env2.api.startArenaRun();
  const r2 = env2.api.state.runs[0];
  assert.strictEqual(r2.slots.left.status, "needs_verification", "AbortError timeout must be needs_verification");
  assert.strictEqual(r2.slots.left.actual_cost_usd, null);
  assert.strictEqual(r2.slots.right.status, "failed", "400 pre-acceptance error is definite unbilled failed");
  assert.strictEqual(r2.slots.right.actual_cost_usd, 0);
  const postsBeforeAttach = env2.fetchCalls.filter((c) => c.method === "POST").length;
  assert.strictEqual(env2.api.attachVerifiedTaskId("left", "vt_verified_left"), true);
  await new Promise((r) => setImmediate(r));
  assert.strictEqual(env2.fetchCalls.filter((c) => c.method === "POST").length, postsBeforeAttach, "attachVerifiedTaskId must send 0 POSTs");
  assert.strictEqual(r2.slots.left.status, "completed");
  assert.strictEqual(r2.slots.left.actual_cost_usd, 1.1029);

  process.stdout.write("PASS test_frontend.js: 39 video models x 3 res x 2 audio, 4 spotlight models, $0 preflight mock (incl. 401 & sessionStorage-only key), first_touch & CTA attribution, 6 proof copy buttons, Seedance nested poll & Mode 2 needs_verification reload/safe-exit\n");
}

function dumpSnippets(outPath) {
  const { api } = loadArena();
  const items = [];
  for (const m of api.CATALOG.models) {
    for (const cfg of [
      { res: "1080p", audio: false, sec: 10 },
      { res: "480p", audio: true, sec: 5 },
      { res: "720p", audio: false, sec: 5 },
    ]) {
      const spec = api.resolveSpec(m, cfg.res, cfg.audio, cfg.sec, null);
      const payload = api.buildPayload(m, spec, "Mock test prompt for " + m.id, "16:9", cfg.audio);
      items.push({
        kind: "video",
        id: m.id,
        protocol: m.protocol,
        submit_endpoint: m.submit_endpoint,
        poll_endpoint: m.poll_endpoint,
        payload,
        code: api.buildPython(m, payload),
        shell: api.buildCurl(m, payload),
      });
    }
  }
  for (const rm of api.RELATED_MODELS) {
    const payload = api.buildSpotlightPayload(rm, "Mock spotlight prompt");
    items.push({
      kind: "spotlight",
      id: rm.id,
      protocol: rm.protocol,
      submit_endpoint: rm.submit_endpoint,
      poll_endpoint: rm.poll_endpoint,
      payload,
      code: api.buildSpotlightPython(rm, payload),
    });
  }
  fs.writeFileSync(outPath, JSON.stringify(items, null, 2), "utf8");
  process.stdout.write("Dumped " + items.length + " snippets to " + outPath + "\n");
}

if (require.main === module) {
  const args = process.argv.slice(2);
  if (args[0] === "--dump-snippets") {
    if (!args[1]) {
      console.error("--dump-snippets requires an output file path");
      process.exit(2);
    }
    dumpSnippets(args[1]);
  } else {
    runTests().catch((err) => {
      console.error(err);
      process.exit(1);
    });
  }
}

module.exports = { loadArena };
