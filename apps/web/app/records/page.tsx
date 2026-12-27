// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Records: decisions (GET /decisions) and reports (GET /reports) in one list, newest first.
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { gateName } from "../lib/case";
import { useI18n } from "../lib/i18n";
import { useMe } from "../lib/me";
import { when } from "../lib/time";
import { ErrorCard } from "../components/shell";

type Row = { type: "decision" | "report"; id: string; at: string; title: string; side: string; tone: string; same: number };
const PAGE = 20;
const TONE: Record<string, string> = { committed: "good", accepted: "good", rejected: "bad", proposed: "warn" };

function DecisionMore({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const w = t.sc.records;
  const [d, setD] = useState<any>(null);
  const [owed, setOwed] = useState<any[]>([]);
  const [err, setErr] = useState("");
  useEffect(() => {
    api.decision(id).then(setD).catch((e) => setErr(errorText(e)));
    api.commitments({ decision: id }).then(setOwed).catch(() => setOwed([]));
  }, [id, lang]);
  if (err) return <p className="bad">{err}</p>;
  if (!d) return <p className="muted">{t.sc.loading}</p>;
  const people = [...new Set((d.decision_makers ?? []).map((p: any) => t.sc.agent[p.who] ?? p.who))].join(t.common2.comma);
  return (
    <dl className="dlog">
      <dt>{w.who}</dt><dd>{people || w.auto}</dd>
      <dt>{w.reason}</dt><dd>{d.outcome?.justification || d.context || w.noReason}</dd>
      {owed.length > 0 && <><dt>{w.todo}</dt><dd><ul className="dlog-list">{owed.map((c) => (
        <li key={c.id}>{c.consequent} ({c.debtor}, {c.due?.slice(0, 10)})</li>))}</ul></dd></>}
    </dl>
  );
}

export default function RecordsPage() {
  const { lang, t } = useI18n();
  const w = t.sc.records;
  const me = useMe();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [filter, setFilter] = useState("all");
  const [find, setFind] = useState("");
  const [open, setOpen] = useState("");
  const [shown, setShown] = useState(PAGE);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    try {
      const [decisions, reports] = await Promise.all([api.decisions({ limit: 200 }), api.reports()]);
      const title = (d: any) => d.kind === "gate" ? `${d.subject.split("/")[0]}${t.common2.comma}${gateName(t, d.subject.split("/")[1] ?? "")}`
        : d.kind === "risk" ? `${d.subject.split("/")[0]}${t.common2.comma}${t.dlog.kinds.risk}` : d.title;
      setRows([
        // a report's own decision record repeats the report: the report is the one to read
        ...decisions.filter((d: any) => d.kind !== "report").map((d: any): Row => ({ type: "decision", id: d.id, at: d.updated_at,
          title: title(d), side: d.status === "proposed" ? w.waiting : t.dlog.statuses[d.status] ?? d.status, tone: TONE[d.status] ?? "muted", same: 0 })),
        ...reports.map((r: any): Row => ({ type: "report", id: r.id, at: r.created_at, title: w.report(t.reports.kinds[r.kind] ?? r.kind),
          side: r.projects ? `${r.projects.join(t.common2.comma)}${t.common2.comma}${r.as_of}` : r.as_of, tone: "muted", same: 0 })),
      ].sort((a, b) => b.at.localeCompare(a.at)));
      setErr("");
    } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); }, [lang]);  // eslint-disable-line react-hooks/exhaustive-deps
  const make = async () => {
    setBusy(true); setNote("");
    try { await api.runScenario("weekly_status"); await load(); setNote(w.ready); setFilter("report"); setShown(PAGE); }
    catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };

  const q = find.trim().toLowerCase();
  const list = (rows ?? []).filter((r) => (filter === "all" || r.type === filter)
    && (!q || `${r.title} ${r.id} ${r.side} ${w.filter[r.type]}`.toLowerCase().includes(q)));
  // agents run often: the same line again and again is one row, with the newest to read
  const rolled = list.reduce<Row[]>((out, r) => {
    const last = out[out.length - 1];
    if (last && last.type === r.type && last.title === r.title && last.side === r.side) last.same += 1;
    else out.push({ ...r });
    return out;
  }, []);
  return (
    <div>
      <div className="page-header">
        <div><h1 className="big">{w.title}</h1><p>{w.desc}</p></div>
        {!me?.read_only && <div className="actions"><button onClick={make} disabled={busy}>{busy ? w.making : w.made}</button></div>}
      </div>
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      <p role="status" className="good">{note}</p>
      <div className="filters">
        <div className="seg" role="group" aria-label={w.title}>
          {["all", "decision", "report"].map((f) => (
            <button key={f} aria-pressed={filter === f} className={filter === f ? "on approve" : ""}
              onClick={() => { setFilter(f); setShown(PAGE); }}>{w.filter[f]}</button>))}
        </div>
        <input className="input" type="search" aria-label={w.find} placeholder={w.findHint} value={find}
          onChange={(e) => { setFind(e.target.value); setShown(PAGE); }} />
      </div>
      {!rows && !err && <p className="muted">{t.sc.loading}</p>}
      {rows && list.length === 0 && <p className="muted">{w.none}</p>}
      <ul className="plain">
        {rolled.slice(0, shown).map((r) => (
          <li key={r.id} className="rec-row">
            <button aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? "" : r.id)}>
              <span className="muted">{w.filter[r.type]}</span>
              <span><b>{r.title}</b> <span className={`${r.tone} small`}>{r.side}</span>
                {r.same > 0 && <span className="muted small">{t.common2.comma}{w.same(r.same)}</span>}</span>
              <span className="muted">{when(r.at, lang)}</span>
            </button>
            {open === r.id && (
              <div className="rec-more">
                {r.type === "decision" && <DecisionMore id={r.id} />}
                <a className="tap-link" href={`/${r.type}s?id=${encodeURIComponent(r.id)}`}>{r.type === "decision" ? w.open : w.openReport}</a>
              </div>)}
          </li>))}
      </ul>
      {rolled.length > shown && <p><button className="ghost" onClick={() => setShown(shown + PAGE)}>{w.more}</button></p>}
      <nav className="more-links"><a href="/decisions">{w.decisions}</a><a href="/reports">{w.reports}</a></nav>
    </div>
  );
}
