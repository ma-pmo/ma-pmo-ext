// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Records what the dashboard reads from the read-only demo, for the static demo: opens every
// page in every language, follows the detail links, tries every dropdown option and button, and
// keeps each GET answer from /api as snapshot.json (runtime-config.js answers from it).
//   node deploy/demo/static/record.mjs --base http://localhost:7860 --out out/snapshot.json
// Needs Google Chrome and apps/web's node_modules (playwright-core).
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const require = createRequire(new URL("../../../apps/web/package.json", import.meta.url));
const { chromium } = require("playwright-core");

const arg = (name, fallback) => {
  const i = process.argv.indexOf(name);
  return i > 0 ? process.argv[i + 1] : fallback;
};
const BASE = arg("--base", "http://localhost:7860").replace(/\/+$/, "");
const OUT = arg("--out", "snapshot.json");
const MAX_CLICKS = Number(arg("--max-clicks", "60"));
const PAGES = ["/", "/case/", "/agents/", "/records/", "/settings/", "/org/", "/projects/", "/raid/", "/resources/", "/approvals/", "/inbox/", "/decisions/",
  "/reports/", "/kpi/", "/evaluation/", "/scenarios/", "/workflows/", "/costs/", "/policy/",
  "/guardrails/", "/roles/", "/integrations/"];
const VIEWS = ["executive", "pmo", "pm", "admin"];

// the same key as runtime-config.js: the path after /api and the query sorted
const keyOf = (url) => {
  const params = [...url.searchParams.entries()].sort(([a, x], [b, y]) => (a + "=" + x < b + "=" + y ? -1 : 1));
  const query = new URLSearchParams(params).toString();
  return url.pathname.slice(4) + (query ? "?" + query : "");
};
const TEXT = /json|text|javascript|markdown|xml/;
const snapshot = {};
const keep = (url, status, headers, buffer) => {
  if (status >= 500 || status === 403) return;
  const type = headers["content-type"] || "application/octet-stream";
  const entry = { status, type };
  if (TEXT.test(type)) entry.body = buffer.toString("utf8");
  else Object.assign(entry, { body: buffer.toString("base64"), base64: true });
  if (headers["content-disposition"]) entry.disposition = headers["content-disposition"];
  snapshot[keyOf(url)] = entry;
};

const browser = await chromium.launch({ channel: "chrome", headless: true });
// each language in a window of its own, at the same time
async function record(lang) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on("dialog", (d) => d.dismiss().catch(() => {}));
  page.on("popup", (p) => p.close().catch(() => {}));
  page.on("response", async (res) => {
    const url = new URL(res.url());
    if (url.origin !== new URL(BASE).origin || !url.pathname.startsWith("/api/")) return;
    if (res.request().method() !== "GET") return;
    try {
      keep(url, res.status(), res.headers(), await res.body());
    } catch { /* a body the browser dropped (a navigation away) */ }
  });

  const settle = () => page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});

  async function explore(path) {
    await page.goto(BASE + path, { waitUntil: "networkidle" }).catch(() => {});
    const links = await page.$$eval("main a[href]", (as) => as.map((a) => a.getAttribute("href")));
    const selects = page.locator("main [role=combobox]:not([disabled])");
    for (let i = 0; i < await selects.count(); i++) {
      for (let k = 0; ; k++) {
        await selects.nth(i).click({ timeout: 2000 }).catch(() => {});
        const options = page.locator("[role=option]");
        if (k >= await options.count()) break;
        await options.nth(k).click({ timeout: 2000 }).catch(() => {});
        await settle();
      }
      await page.keyboard.press("Escape");
    }
    for (let i = 0; i < MAX_CLICKS; i++) {
      const buttons = await page.$$("main button:not([disabled])");
      if (i >= buttons.length) break;
      await buttons[i].click({ timeout: 2000 }).catch(() => {});
      await settle();
      if (!page.url().startsWith(BASE + path.split("?")[0])) {
        await page.goto(BASE + path, { waitUntil: "networkidle" }).catch(() => {});
      }
    }
    return links.filter((h) => h && h.startsWith("/") && !h.startsWith("/api/"));
  }

  const seen = new Set();
  const queue = [...PAGES, ...VIEWS.map((v) => `/?view=${v}`)];
  while (queue.length) {
    const path = queue.shift();
    const withLang = `${path}${path.includes("?") ? "&" : "?"}lang=${lang}`;
    if (seen.has(path)) continue;
    seen.add(path);
    const found = await explore(withLang);
    // detail pages (?id=...) of the pages above; the pages themselves are already queued
    for (const href of found) {
      const [p, q] = href.split("?");
      const dir = p.endsWith("/") ? p : p + "/";
      if (q && !seen.has(`${dir}?${q}`) && !/lang=/.test(q)) queue.push(`${dir}?${q}`);
    }
    process.stdout.write(`${lang} ${path} (${Object.keys(snapshot).length})\n`);
  }
  await context.close();
}
await Promise.all(["en", "ko", "zh", "ja"].map(record));
await browser.close();

// what-if for every task of every project and 1-30 days, as typed in the project page
for (const [key, entry] of Object.entries(snapshot)) {
  const m = /^\/projects\/([^/?]+)\?(.*)$/.exec(key);
  if (!m) continue;
  const ids = new Set(entry.body.match(/"T-[A-Za-z0-9-]+"/g)?.map((s) => s.slice(1, -1)) || []);
  for (const task of ids) {
    for (let days = 1; days <= 30; days++) {
      const url = new URL(`${BASE}/api/projects/${m[1]}/what-if?${m[2]}`);
      url.searchParams.set("task", task);
      url.searchParams.set("days", String(days));
      const res = await fetch(url);
      keep(url, res.status, Object.fromEntries(res.headers), Buffer.from(await res.arrayBuffer()));
    }
  }
}

writeFileSync(OUT, JSON.stringify(snapshot));
console.log(`${Object.keys(snapshot).length} answers -> ${OUT}`);
