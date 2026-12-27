// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Today: what needs a decision, one card per problem (GET /cases), and what other people owe
// (GET /commitments). `/?view=executive|pmo|pm|admin` still opens the overview by role.
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, errorText } from "./lib/api";
import { agentName, caseHref, caseTitle, splitLine, type Cases } from "./lib/case";
import { useI18n } from "./lib/i18n";
import { useMe } from "./lib/me";
import { usePlace } from "./lib/place";
import { ErrorCard } from "./components/shell";
import { Overview } from "./components/overview";

type Owed = { id: string; kind: string; debtor: string; consequent: string; due: string | null; state: string;
  project_id: string | null };
const OPEN = ["conditional", "active", "violated"];
const SHOWN = 6;

function Today() {
  const { lang, t } = useI18n();
  const w = t.sc.today;
  const me = useMe();
  const { portfolio: scope } = usePlace();
  const [data, setData] = useState<Cases | null>(null);
  const [owed, setOwed] = useState<Owed[]>([]);
  const [sent, setSent] = useState<Record<string, boolean>>({});
  const [err, setErr] = useState("");

  useEffect(() => {
    api.cases(scope).then((got: Cases) => { setData(got); setErr(""); }).catch((e) => setErr(errorText(e)));
    api.commitments().then((rows: Owed[]) => setOwed(rows.filter((c) => OPEN.includes(c.state)))).catch(() => setOwed([]));
  }, [lang, scope]);

  const here = new Set([...(data?.cases ?? []), ...(data?.clear ?? [])].map((x) => x.project_id));
  const waiting = owed.filter((c) => !c.project_id || here.has(c.project_id))
    .sort((a, b) => (a.due ?? "9").localeCompare(b.due ?? "9"));
  const remind = async (id: string) => {
    try { await api.commitmentOp(id, "remind", { by: me?.auth_enabled ? me.subject : "PMO" }); setSent((s) => ({ ...s, [id]: true })); }
    catch (e) { setErr(errorText(e)); }
  };

  return (
    <div>
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      {!data && !err && <p className="muted">{t.sc.loading}</p>}
      {data && (<>
        <h1 className="big">{w.title(data.cases.length)}</h1>
        <p className="lede">{data.waiting > 0 ? w.grouped(data.waiting) : w.calm}</p>
        <div className="split">
          <div className="split-main">
            {data.cases.map((c) => (
              <a key={c.project_id ?? "-"} className={`case-card${c.split ? " split-open" : ""}`} href={caseHref(c)}>
                <span className="case-meta">
                  <span>{c.project_id ?? w.portfolio}{t.common2.comma}{w.requests(c.waiting)}</span>
                  <b className={c.split ? "bad" : "good"}>{c.split ? w.split : w.agreed}</b>
                </span>
                <span className="case-title">{caseTitle(t, c)}</span>
                <span className="case-line">{c.split ? splitLine(t, c)
                  : [...new Set(c.questions.map((q) => agentName(t, (q as any).sender)))].join(t.common2.comma)}</span>
              </a>))}
            {data.clear.map((p) => <p key={p.project_id} className="calm">{w.clear(p.project_id, p.slack_days)}</p>)}
          </div>
          <section className="split-side" aria-labelledby="waiting-title">
            <h2 id="waiting-title" className="mid">{w.waiting}</h2>
            {waiting.length === 0 ? <p className="muted">{w.noWaiting}</p> : (
              <ul className="plain">
                {waiting.slice(0, SHOWN).map((c) => {
                  const day = c.due?.slice(0, 10) ?? "–";
                  return (
                    <li key={c.id} className="owed">
                      <span className="grow">
                        <span className="owed-what">{c.consequent}</span>
                        <span className={c.state === "violated" ? "bad small" : "muted"}>
                          {c.debtor}<br />{c.state === "violated" ? w.overdue(day) : w.due(day)}</span>
                      </span>
                      {c.kind === "question" ? <a className="btn ghost" href="/inbox">{w.answer}</a> : !me?.read_only && (
                        <button className="ghost" disabled={sent[c.id]} onClick={() => remind(c.id)}
                          aria-label={`${sent[c.id] ? w.reminded : w.remind}: ${c.consequent}`}>{sent[c.id] ? w.reminded : w.remind}</button>)}
                    </li>);
                })}
              </ul>)}
            {waiting.length > SHOWN && <a className="tap-link" href="/inbox">{w.more(waiting.length)}</a>}
          </section>
        </div>
      </>)}
      <nav className="more-links">
        <a href="/inbox">{w.all}</a><a href="/approvals">{w.oneByOne}</a><a href="/?view=pmo">{w.scores}</a>
      </nav>
    </div>
  );
}

function Home() {
  return useSearchParams().get("view") ? <Overview /> : <Today />;
}

export default function HomePage() {
  return <Suspense><Home /></Suspense>;
}
