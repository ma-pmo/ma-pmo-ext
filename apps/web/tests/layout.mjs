// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Layout check: opens every dashboard page at several screen sizes, in every language and both
// themes, and reports what a person would trip over, to the pixel:
//   page-overflow  the page scrolls sideways
//   offscreen      an element sticks out of the screen (outside a sideways-scrolling box)
//   spill          content sticks out of its card
//   clipped        text cut off without an ellipsis, by itself or by a box around it
//   scroll-x       a box other than a table or a graph that scrolls sideways
//   overlap        two controls (links, buttons, fields) on top of each other
//   small-target   a control smaller than 24 x 24 px on a touch screen (WCAG 2.2, 2.5.8)
//   tiny-text      text smaller than 11 px
//   console        an error in the browser console
//
// Needs the API with demo data and the dashboard running, and Google Chrome:
//   node tests/layout.mjs [--base http://localhost:3000] [--api http://localhost:8000]
//                         [--out report.json] [--quick] [--only kpi,case] [--stretch 0.03] [--font Verdana]
// Exits 1 when it finds anything. --quick checks one language and the light theme only.
import { writeFileSync } from "node:fs";
import { chromium } from "playwright-core";

const arg = (name, fallback) => {
  const i = process.argv.indexOf(name);
  return i > 0 ? process.argv[i + 1] : fallback;
};
const BASE = arg("--base", "http://localhost:3000");
const API = arg("--api", "http://localhost:8000");
const OUT = arg("--out", "");
const ONLY = arg("--only", "");  // page names, comma separated
const QUICK = process.argv.includes("--quick");
// fonts differ between systems (Linux renders wider than macOS): --stretch 0.03 adds that much
// letter spacing (em) to try a layout with wider text than this machine has
const STRETCH = Number(arg("--stretch", "0"));
// --font Verdana comes closest to CI: it is about as wide as DejaVu Sans, the default on Linux
const FONT = arg("--font", "");

const SIZES = [
  { name: "phone", width: 375, height: 812, touch: true },
  { name: "tablet", width: 768, height: 1024, touch: true },
  { name: "laptop", width: 1280, height: 800, touch: false },
  { name: "desktop", width: 1440, height: 900, touch: false },
];
const LANGS = QUICK ? ["ko"] : ["en", "ko", "zh", "ja"];
const THEMES = QUICK ? ["light"] : ["light", "dark"];

async function pages() {
  const runs = await (await fetch(`${API}/runs?workflow=risk_escalation&limit=1`)).json();
  const run = runs[0]?.run_id;
  return [
    { name: "today", path: "/" },
    { name: "case", path: "/case?project=PROJ-31" },
    { name: "case-each", path: "/case?project=PROJ-31", open: "each" },
    { name: "overview-pmo", path: "/?view=pmo" },
    { name: "overview-executive", path: "/?view=executive" },
    { name: "overview-pm", path: "/?view=pm" },
    { name: "overview-admin", path: "/?view=admin" },
    { name: "kpi", path: "/kpi" },
    { name: "projects", path: "/projects" },
    { name: "project", path: "/projects?id=PROJ-31" },
    { name: "project-risk", path: "/projects?id=PROJ-31&tab=risk" },
    { name: "project-people", path: "/projects?id=PROJ-31&tab=people" },
    { name: "agents", path: "/agents" },
    { name: "records", path: "/records" },
    { name: "settings", path: "/settings" },
    { name: "raid", path: "/raid" },
    { name: "resources", path: "/resources" },
    { name: "scenarios", path: "/scenarios" },
    { name: "scenario-trace", path: "/scenarios", open: "trace" },
    { name: "workflows", path: "/workflows?id=risk_escalation" },
    ...(run ? [{ name: "workflow-run", path: `/workflows?id=risk_escalation&run=${run}` }] : []),
    { name: "workflow-editor", path: "/workflows?id=risk_escalation", open: "editor" },
    { name: "approvals", path: "/approvals" },
    { name: "decisions", path: "/decisions" },
    { name: "inbox", path: "/inbox" },
    { name: "roles", path: "/roles" },
    { name: "org", path: "/org" },
    { name: "policy", path: "/policy" },
    { name: "guardrails", path: "/guardrails" },
    { name: "reports", path: "/reports" },
    { name: "evaluation", path: "/evaluation" },
    { name: "costs", path: "/costs" },
    { name: "integrations", path: "/integrations" },
    { name: "dropdown", path: "/agents", open: "dropdown" },
    { name: "calendar", path: "/policy", open: "calendar" },
    { name: "raid-form", path: "/raid", open: "raid-form" },
  ];
}

// Runs inside the page. Returns the problems it sees.
function inspect({ touch }) {
  const W = window.innerWidth;
  const found = [];
  const path = (el) => {
    const parts = [];
    for (let e = el; e && e !== document.body && parts.length < 4; e = e.parentElement) {
      const cls = [...e.classList].slice(0, 2).map((c) => `.${c}`).join("");
      parts.unshift(`${e.tagName.toLowerCase()}${cls}`);
    }
    return parts.join(" > ");
  };
  const text = (el) => (el.innerText || el.getAttribute("aria-label") || el.value || "").trim().slice(0, 50);
  const shown = (el) => {
    if (!el.checkVisibility()) return false;  // inside a closed <details>
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;  // 1 px boxes are screen-reader-only text
  };
  const scroller = (el) => {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const ox = getComputedStyle(p).overflowX;
      if ((ox === "auto" || ox === "scroll") && p.scrollWidth > p.clientWidth + 1) return p;
    }
    return null;
  };
  const all = [...document.body.querySelectorAll("*")].filter((el) => shown(el));
  // the part of an element its clipping boxes let through
  const visible = (el) => {
    let r = el.getBoundingClientRect();
    let { left, right, top, bottom } = r;
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      if (getComputedStyle(p).overflowX === "visible" && getComputedStyle(p).overflowY === "visible") continue;
      const q = p.getBoundingClientRect();
      left = Math.max(left, q.left); right = Math.min(right, q.right);
      top = Math.max(top, q.top); bottom = Math.min(bottom, q.bottom);
    }
    return { left, right, top, bottom, width: right - left, height: bottom - top };
  };
  const ownText = (el) => [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  const ellipsis = (el) => {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      if (getComputedStyle(e).textOverflow === "ellipsis") return true;
    }
    return false;
  };
  // an open list or calendar covers the page on purpose, and the page scrolls under a sticky header
  const layer = (el) => {
    if (el.closest(".pop, dialog")) return "overlay";
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const pos = getComputedStyle(e).position;
      if (pos === "fixed" || pos === "sticky") return "pinned";
    }
    return "page";
  };

  if (document.documentElement.scrollWidth > W + 1) {
    found.push({ kind: "page-overflow", where: "document", detail: `${document.documentElement.scrollWidth}px wide in a ${W}px screen` });
  }
  // the outermost element that leaves the screen, unless a box scrolls it sideways
  for (const el of all) {
    const r = el.getBoundingClientRect();
    if ((r.right > W + 1 || r.left < -1) && !scroller(el)) {
      const p = el.parentElement.getBoundingClientRect();
      if (p.right > W + 1 || p.left < -1) continue;
      found.push({ kind: "offscreen", where: path(el), text: text(el), detail: `${Math.round(r.left)}..${Math.round(r.right)} of ${W}` });
    }
  }
  // content that leaves its card
  for (const card of document.querySelectorAll(".card")) {
    if (!shown(card)) continue;
    const c = card.getBoundingClientRect();
    for (const el of card.querySelectorAll("*")) {
      if (!shown(el) || scroller(el) && scroller(el) !== card && card.contains(scroller(el))) continue;
      const r = el.getBoundingClientRect();
      if (r.right > c.right + 2 || r.left < c.left - 2) {
        const p = el.parentElement.getBoundingClientRect();
        if (p.right > c.right + 2 || p.left < c.left - 2) continue;
        found.push({ kind: "spill", where: path(el), text: text(el), detail: `${Math.round(r.right - c.right)}px past the card` });
      }
    }
  }
  // text cut off without an ellipsis, by its own box or one around it
  for (const el of all) {
    if (!ownText(el) || ellipsis(el)) continue;
    const s = getComputedStyle(el);
    const clips = ["hidden", "clip"].includes(s.overflowX);
    const r = el.getBoundingClientRect();
    const v = visible(el);
    if (clips && el.scrollWidth > el.clientWidth + 1) {
      found.push({ kind: "clipped", where: path(el), text: text(el), detail: `${el.scrollWidth}px of text in ${el.clientWidth}px` });
    } else if (v.width > 0 && v.width < r.width - 1 && !scroller(el)) {
      found.push({ kind: "clipped", where: path(el), text: text(el), detail: `${Math.round(v.width)} of ${Math.round(r.width)}px shown` });
    }
  }
  // boxes that scroll sideways when only tables, graphs and code are meant to
  for (const el of all) {
    const ox = getComputedStyle(el).overflowX;
    if ((ox === "auto" || ox === "scroll") && el.scrollWidth > el.clientWidth + 1
        && !el.matches(".table-wrap, .wf-graph, pre, code, .scroll-x")) {
      found.push({ kind: "scroll-x", where: path(el), text: text(el).slice(0, 30), detail: `${el.scrollWidth}px in ${el.clientWidth}px` });
    }
  }
  // controls on top of each other
  const controls = all.filter((el) => el.matches("a[href], button, input:not([type=hidden]), textarea, [role=button], [role=option], [role=tab]"));
  for (let i = 0; i < controls.length; i++) {
    const a = visible(controls[i]);
    for (let j = i + 1; j < controls.length; j++) {
      if (controls[i].contains(controls[j]) || controls[j].contains(controls[i])) continue;
      if (layer(controls[i]) !== layer(controls[j])) continue;
      const b = visible(controls[j]);
      const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (w > 2 && h > 2) {
        found.push({ kind: "overlap", where: `${path(controls[i])}  ×  ${path(controls[j])}`, text: `${text(controls[i])} / ${text(controls[j])}`, detail: `${Math.round(w)}x${Math.round(h)}px` });
      }
    }
  }
  if (touch) {
    for (const el of controls) {
      // a link inside running text, and a box whose label is the target, are exempt (2.5.8)
      const inline = el.tagName === "A" && [...el.parentElement.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      const label = el.closest("label");
      const target = (el.type === "checkbox" || el.type === "radio") && label ? label : el;
      const r = target.getBoundingClientRect();
      if (!inline && (r.width < 24 || r.height < 24)) {
        found.push({ kind: "small-target", where: path(target), text: text(target), detail: `${Math.round(r.width)}x${Math.round(r.height)}px` });
      }
    }
  }
  for (const el of all) {
    const size = parseFloat(getComputedStyle(el).fontSize);
    if (ownText(el) && size < 11) {
      found.push({ kind: "tiny-text", where: path(el), text: text(el), detail: `${size}px` });
    }
  }
  return found;
}

async function open(page, how, lang) {
  if (how === "editor") {
    const edit = page.locator(".page-header .wf-edit-btn, .card .wf-edit-btn.ghost").first();
    if (await edit.isVisible()) {
      await edit.click();
      await page.waitForTimeout(600);
      return true;
    }
    return false;  // phones: editing needs a wider screen
  }
  const opens = { dropdown: "main [role=combobox]", calendar: ".date button", each: ".link-btn", "raid-form": ".page-header button:not(.icon-btn)" };
  if (opens[how]) {
    await page.locator(opens[how]).first().click();
    await page.waitForTimeout(300);
    return true;
  }
  if (how === "trace") {
    const all = await (await fetch(`${API}/scenarios?lang=${lang}`)).json();
    const { title } = (all.scenarios ?? all).find((s) => s.id === "quarterly_review");
    await page.locator(".card", { hasText: title }).locator("button").first().click();
    await page.waitForSelector("text=/(Insight —|인사이트 —|洞察：|分析：)/", { timeout: 20000 });
    await page.waitForTimeout(500);
    return true;
  }
  return true;
}

const browser = await chromium.launch({ channel: "chrome", headless: true });
const report = [];
// the sizes run side by side, each in its own browser window: more at once and one API with
// demo data answers too slowly
await Promise.all(SIZES.map(async (size) => { for (const theme of THEMES) await check(size, theme); }));
await browser.close();

async function check(size, theme) {
  const ctx = await browser.newContext({
    viewport: { width: size.width, height: size.height }, colorScheme: theme,
    hasTouch: size.touch, isMobile: size.width < 768,
  });
  for (const lang of LANGS) {
    for (const p of (await pages()).filter((x) => !ONLY || ONLY.split(",").includes(x.name))) {
      const page = await ctx.newPage();
      const errors = [];
      page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 160)); });
      page.on("pageerror", (e) => errors.push(String(e).slice(0, 160)));
      await page.goto(`${BASE}${p.path}${p.path.includes("?") ? "&" : "?"}lang=${lang}`);
      await page.waitForLoadState("networkidle");
      if (STRETCH) await page.addStyleTag({ content: `body { letter-spacing: ${STRETCH}em; }` });
      if (FONT) await page.addStyleTag({ content: `*:not(code, pre) { font-family: "${FONT}", sans-serif !important; }` });
      await page.waitForTimeout(500);
      if (!(await open(page, p.open, lang))) { await page.close(); continue; }
      const found = await page.evaluate(inspect, { touch: size.touch });
      for (const e of errors) found.push({ kind: "console", where: "console", detail: e });
      for (const f of found) report.push({ page: p.name, size: size.name, lang, theme, ...f });
      await page.close();
    }
  }
  await ctx.close();
}

// the same problem on several sizes, languages or themes is reported once, with where it shows
const grouped = new Map();
for (const r of report) {
  const key = `${r.kind}|${r.page}|${r.where}`;
  const g = grouped.get(key) ?? { kind: r.kind, page: r.page, where: r.where, text: r.text, detail: r.detail, seen: new Set() };
  g.seen.add(`${r.size}/${r.lang}/${r.theme}`);
  grouped.set(key, g);
}
const problems = [...grouped.values()].map((g) => ({ ...g, seen: [...g.seen].sort() }));
if (OUT) writeFileSync(OUT, JSON.stringify(problems, null, 1));
for (const p of problems) {
  console.log(`${p.kind.padEnd(13)} ${p.page.padEnd(16)} ${p.where}  ${p.text ? `"${p.text}" ` : ""}(${p.detail}) on ${p.seen.length}: ${p.seen.slice(0, 3).join(", ")}${p.seen.length > 3 ? ", …" : ""}`);
}
// on GitHub the problems also show on the pull request, without opening the log
if (process.env.GITHUB_ACTIONS) {
  const line = (s) => String(s ?? "").replace(/%/g, "%25").replace(/\r?\n/g, " ");
  for (const p of problems.slice(0, 10)) {
    console.log(`::error title=Layout::${line(`${p.kind} on ${p.page}: ${p.where} (${p.detail}) at ${p.seen.join(", ")}`)}`);
  }
}
console.log(`${problems.length} layout problems`);
process.exit(problems.length ? 1 : 0);
