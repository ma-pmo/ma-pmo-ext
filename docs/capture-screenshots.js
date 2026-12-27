// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Capture README screenshots and demo-GIF frames from a locally running dashboard.
//
// Prerequisites: API and dashboard running with demo data (`make db-init`, then
// `MA_PMO_REPORT_AS_OF=2026-02-16 python docs/capture_seed.py` for sample spend, recommendations
// and reports, then `make api` and `make web` with the same MA_PMO_REPORT_AS_OF),
// Google Chrome, and `npm install playwright-core` in a scratch folder.
// usage: node capture-screenshots.js <outDir> [--gif] [--base http://localhost:3000] [--api http://localhost:8000]
// Writes <page>-<en|ko>.png for today, case, agents, overview, dashboard, scenarios, scenario-trace, approvals, review (a held
// decision in the queue), reports (the seed's last weekly status report in that language),
// evaluation, integrations, workflows (with a run), run-board, workflow-editor, costs and
// recommendations (1440x900 @2x, light theme). With --gif, frames go to <outDir>/frames named NNN_<hold>.png,
// where <hold> is the frame duration in ticks.
const { chromium } = require("playwright-core");
const fs = require("fs");
const path = require("path");

const args = process.argv.slice(2);
const outDir = args[0];
const gif = args.includes("--gif");
const BASE = args.includes("--base") ? args[args.indexOf("--base") + 1] : "http://localhost:3000";
const API = args.includes("--api") ? args[args.indexOf("--api") + 1] : "http://localhost:8000";
if (!outDir) {
  console.error("usage: node capture-screenshots.js <outDir> [--gif] [--base URL]");
  process.exit(2);
}
fs.mkdirSync(outDir, { recursive: true });

// the Next.js dev badge (next dev) is not part of the product: keep it out of the pictures
const hideDevBadge = (context) => context.addInitScript(() => {
  const style = () => {
    const el = document.createElement("style");
    el.textContent = "nextjs-portal { display: none !important; }";
    document.head.appendChild(el);
  };
  if (document.head) style(); else document.addEventListener("DOMContentLoaded", style);
});

(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });

  // 1) one screenshot per page and language
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, colorScheme: "light" });
  await hideDevBadge(ctx);
  const page = await ctx.newPage();
  const go = async (route, lang) => {
    await page.goto(`${BASE}${route}${route.includes("?") ? "&" : "?"}lang=${lang}`);
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(600);
  };
  const shot = (name) => page.screenshot({ path: path.join(outDir, name) });
  const top = async (locator) => {  // put a section at the top of the screen
    await locator.first().evaluate((el) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 72));
    await page.waitForTimeout(400);
  };
  const latest = await (await fetch(`${API}/runs?workflow=risk_escalation&limit=1`)).json();
  const run = (Array.isArray(latest) ? latest : latest.runs)[0].run_id;

  for (const lang of ["en", "ko"]) {
    await go("/", lang); await shot(`today-${lang}.png`);
    await go("/case?project=PROJ-31", lang); await shot(`case-${lang}.png`);
    await go("/agents", lang); await shot(`agents-${lang}.png`);
    await go("/?view=pmo", lang); await shot(`overview-${lang}.png`);
    await go("/?view=executive", lang); await shot(`overview-executive-${lang}.png`);
    await go("/?view=pm", lang); await shot(`overview-pm-${lang}.png`);
    await go("/kpi", lang); await shot(`dashboard-${lang}.png`);
    // one project: milestones, gates, tasks with float, and a what-if for a late task
    await go("/projects?id=PROJ-31", lang);
    await page.locator("button", { hasText: lang === "ko" ? "계산" : "Check" }).click();
    await page.waitForTimeout(700); await shot(`project-${lang}.png`);
    await go("/raid", lang); await shot(`raid-${lang}.png`);
    await go("/resources", lang); await shot(`resources-${lang}.png`);
    await go("/scenarios", lang); await shot(`scenarios-${lang}.png`);
    const title = lang === "ko" ? "분기 포트폴리오 통합 리뷰" : "Quarterly portfolio review";
    await page.locator(".card", { hasText: title }).locator("button").click();
    await page.waitForSelector(lang === "ko" ? "text=인사이트 —" : "text=Insight —");
    await page.waitForTimeout(900); await shot(`scenario-trace-${lang}.png`);
    await go("/approvals", lang); await shot(`approvals-${lang}.png`);
    // the item, its reason row, the review
    await top(page.locator("tr:has(+ tr + tr.rv-row)")); await shot(`review-${lang}.png`);
    // the seed's third weekly status report in this language: it has changes to show
    const weekly = (await (await fetch(`${API}/reports?kind=status&limit=100`)).json())
      .find((r) => r.language === lang && r.as_of === "2026-02-16");
    await go(`/reports${weekly ? `?id=${weekly.id}` : ""}`, lang);
    await page.waitForSelector(".report-frame"); await page.waitForTimeout(1500);
    await shot(`reports-${lang}.png`);
    await go("/evaluation", lang); await shot(`evaluation-${lang}.png`);
    await go("/integrations", lang); await shot(`integrations-${lang}.png`);
    await go(`/workflows?id=risk_escalation&run=${run}`, lang); await shot(`workflows-${lang}.png`);
    await page.waitForSelector(".card h2 >> text=" + (lang === "ko" ? "게시판" : "Board"));
    await top(page.locator(".card", { has: page.locator("h2", { hasText: lang === "ko" ? /^게시판$/ : /^Board$/ }) }));
    await shot(`run-board-${lang}.png`);
    await go("/workflows?id=risk_escalation", lang);
    await page.locator(".wf-edit-btn", { hasText: lang === "ko" ? "편집" : "Edit" }).first().click();
    await page.waitForTimeout(500); await top(page.locator(".wf-edit-only")); await shot(`workflow-editor-${lang}.png`);
    await go("/costs", lang); await shot(`costs-${lang}.png`);
    await top(page.locator(".card", { hasText: lang === "ko" ? "모델 추천" : "Model recommendations" }));
    await shot(`recommendations-${lang}.png`);
    // decisions, commitments and roles (roadmaps 8, 9), policy and guardrails (roadmap 10)
    for (const page_ of ["decisions", "inbox", "roles", "org", "policy", "guardrails"]) {
      await go(`/${page_}`, lang);
      if (page_ === "guardrails") {  // what the guardrails found, not every allow
        await page.locator(".check-target input").check(); await page.waitForTimeout(800);
      }
      await shot(`${page_}-${lang}.png`);
    }
  }
  await ctx.close();

  // 2) GIF frames (1x scale, smaller viewport): today → a decision → agents → scenario run → its workflow →
  //    a report written and shown → costs → evaluation → Korean
  if (gif) {
    const framesDir = path.join(outDir, "frames");
    fs.mkdirSync(framesDir, { recursive: true });
    const g = await browser.newContext({ viewport: { width: 1280, height: 760 }, deviceScaleFactor: 1, locale: "en-US" });
    await hideDevBadge(g);
    const p = await g.newPage();
    let n = 0;
    const snap = (hold = 1) => p.screenshot({ path: path.join(framesDir, `${String(n++).padStart(3, "0")}_${hold}.png`) });
    const scroll = async (y, steps = 4) => {
      const start = await p.evaluate(() => window.scrollY);
      for (let i = 1; i <= steps; i++) {
        await p.evaluate((v) => window.scrollTo(0, v), start + ((y - start) * i) / steps);
        await p.waitForTimeout(80);
        await snap(i === steps ? 6 : 1);
      }
    };
    const nav = async (label, wait = 500) => {
      await p.goto(`${BASE}${label}`);
      await p.waitForLoadState("networkidle"); await p.waitForTimeout(wait);
    };

    await p.goto(`${BASE}/?lang=en`); await p.waitForLoadState("networkidle"); await p.waitForTimeout(600);
    await snap(14);
    // decide the first case, then look at the agents
    await p.locator("main a[href*='/case']").first().click(); await p.waitForLoadState("networkidle"); await p.waitForTimeout(600); await snap(14);
    await p.getByRole("button", { name: "Go ahead on conditions" }).click(); await p.locator("#why").fill("One more QA engineer recovers the schedule"); await snap(10);
    await p.locator("main button.wide").click(); await p.waitForTimeout(2500); await p.evaluate(() => window.scrollTo(0, 0)); await snap(14);
    await nav("/agents"); await snap(12);
    await nav("/scenarios"); await snap(8);
    await p.locator(".card", { hasText: "Risk early warning" }).locator("button").click();
    await p.waitForSelector("text=Insight —"); await p.waitForTimeout(900);
    await snap(10); await scroll(await p.evaluate(() => window.scrollY + 480), 4);
    const ran = await (await fetch(`${API}/runs?workflow=risk_rebalance&limit=1`)).json();
    await p.goto(`${BASE}/workflows?id=risk_rebalance&run=${(Array.isArray(ran) ? ran : ran.runs)[0].run_id}&lang=en`);
    await p.waitForLoadState("networkidle"); await p.waitForTimeout(800); await snap(12);
    await nav("/reports", 700);
    await p.locator(".page-header button").click(); await p.waitForTimeout(200); await snap(6);
    await p.getByRole("menuitem", { name: "Executive briefing" }).click();
    await p.waitForTimeout(1800); await snap(14);
    await nav("/projects?id=PROJ-31", 700); await snap(12);
    await nav("/costs", 700); await snap(12);
    await nav("/evaluation", 700); await snap(14);
    await p.locator(".topbar button", { hasText: "한국어" }).click();
    await p.waitForLoadState("networkidle"); await p.waitForTimeout(900);
    await snap(14);
    await nav("/", 600); await snap(12);
    await g.close();
  }

  await browser.close();
  console.log(`saved to ${outDir}`);
})().catch((e) => { console.error(e); process.exit(1); });
