// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Static demo (Hugging Face static Space): no server. The dashboard calls /api as usual; this
// script answers from snapshot.json, recorded from the read-only demo by record.mjs. Anything
// that would change data gets the same 403 the read-only API gives; a read that was not
// recorded gets a 404 that says so. Links to /api/... (downloads, reports) open from it too.
window.__MA_PMO__ = { apiBase: "/api" };
(() => {
  const realFetch = window.fetch.bind(window);
  const MSG = {
    en: { readOnly: "this is a read-only demo: install MA-PMO to change data or run agents",
          missing: "not part of this static demo: install MA-PMO to try it" },
    ko: { readOnly: "읽기 전용 데모입니다: 데이터를 바꾸거나 에이전트를 실행하려면 MA-PMO를 설치해 주세요",
          missing: "이 정적 데모에는 없는 화면입니다: MA-PMO를 설치해서 써 보세요" },
    zh: { readOnly: "这是只读演示：要修改数据或运行智能体，请安装 MA-PMO",
          missing: "此静态演示不包含这项内容：请安装 MA-PMO 后试用" },
    ja: { readOnly: "読み取り専用のデモです。データの変更やエージェントの実行には MA-PMO をインストールしてください",
          missing: "この静的デモには含まれていません。MA-PMO をインストールしてお試しください" },
  };
  let snapshot;
  const load = () => (snapshot ||= realFetch("/snapshot.json").then((r) => r.json()));
  // the same key as record.mjs: the path after /api and the query sorted
  const keyOf = (url) => {
    const params = [...url.searchParams.entries()].sort(([a, x], [b, y]) => (a + "=" + x < b + "=" + y ? -1 : 1));
    const query = new URLSearchParams(params).toString();
    return url.pathname.slice(4) + (query ? "?" + query : "");
  };
  const apiUrl = (input) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    return url.origin === location.origin && url.pathname.startsWith("/api/") ? url : null;
  };
  const langOf = (url) => (Object.hasOwn(MSG, url.searchParams.get("lang")) ? url.searchParams.get("lang") : "en");
  const json = (status, body) =>
    new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  const bodyOf = (hit) =>
    hit.base64 ? Uint8Array.from(atob(hit.body), (c) => c.charCodeAt(0)) : hit.body;
  const answer = async (url, method) => {
    if (method !== "GET" && method !== "HEAD") return json(403, { detail: MSG[langOf(url)].readOnly });
    const hit = (await load())[keyOf(url)];
    if (!hit) return json(404, { detail: MSG[langOf(url)].missing });
    const headers = { "content-type": hit.type };
    if (hit.disposition) headers["content-disposition"] = hit.disposition;
    return new Response(bodyOf(hit), { status: hit.status, headers });
  };

  window.fetch = (input, init) => {
    const url = apiUrl(input);
    if (!url) return realFetch(input, init);
    const method = ((init && init.method) || (typeof input === "string" ? "GET" : input.method) || "GET").toUpperCase();
    return answer(url, method);
  };

  // plain links to the API (an evaluation report, a template download), and links to pages:
  // the Space's file server finds projects/index.html only by that name, not as /projects or
  // /projects/, so page links go to the file
  document.addEventListener("click", async (event) => {
    const a = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (!a || a.target === "_blank" || event.metaKey || event.ctrlKey || event.shiftKey) return;
    const page = new URL(a.href, location.href);
    if (page.origin === location.origin && !page.pathname.startsWith("/api/")
        && !page.pathname.split("/").pop().includes(".")) {
      event.preventDefault();
      location.assign(page.pathname.replace(/\/?$/, "/index.html") + page.search + page.hash);
      return;
    }
    const url = apiUrl(a.href);
    if (!url) return;
    event.preventDefault();
    const res = await answer(url, "GET");
    const blob = new Blob([await res.arrayBuffer()], { type: res.headers.get("content-type") || "" });
    const href = URL.createObjectURL(blob);
    const name = /filename="([^"]+)"/.exec(res.headers.get("content-disposition") || "");
    if (name || a.hasAttribute("download")) {
      Object.assign(document.createElement("a"), { href, download: name ? name[1] : "" }).click();
    } else {
      window.open(href, "_blank", "noopener");
    }
  }, true);
})();
