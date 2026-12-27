// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// RAID log (UI/UX phase 3): risks, assumptions, issues and dependencies, found by the agents or
// written by people, each with an owner and actions. An action is a commitment: it shows in the
// owner's inbox and is escalated when missed. GET/POST /raid (core/raid.py).
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, PageHeader, ErrorCard } from "../components/shell";
import { RiskChance, type Assessment } from "../components/risk-chance";
import { Icon } from "../components/icons";

const KINDS = ["risk", "assumption", "issue", "dependency"];
const STATE_TONE: Record<string, string> = { active: "accent", conditional: "", satisfied: "green", violated: "red" };

type Item = {
  key: string; kind: string; project_id: string; title: string; detail: string; owner: string;
  assessment?: Assessment | null;
  status: string; resolution: string; source: string; cleared: boolean;
  actions: { id: string; text: string; owner: string; due: string; state: string; escalation: number }[];
};

function Row({ item, onDone }: { item: Item; onDone: () => void }) {
  const { t } = useI18n();
  const r = t.rd;
  const { portfolio: scope } = usePlace();
  const [mode, setMode] = useState<"" | "act" | "close">("");
  const [text, setText] = useState("");
  const [owner, setOwner] = useState(item.owner);
  const [due, setDue] = useState("");
  const [resolution, setResolution] = useState("");
  const [err, setErr] = useState("");
  const send = async (f: () => Promise<unknown>) => {
    try { await f(); setMode(""); setErr(""); onDone(); } catch (e) { setErr(errorText(e)); }
  };
  const id = item.key.replace(/[^a-zA-Z0-9]/g, "-");
  return (
    <li className="raid-item">
      <div className="raid-head">
        <b className="wrap">{item.title}</b>
        <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
          {item.project_id && <span className="chip">{item.project_id}</span>}
          <span className="badge">{r.sources[item.source] ?? item.source}</span>
          {item.cleared && <span className="badge amber">{r.cleared}</span>}
          {item.status === "closed" && <span className="badge green">{r.closed}</span>}
          {item.owner && <span className="muted">{r.owner}: {item.owner}</span>}
        </div>
      </div>
      {item.detail && <p className="muted wrap" style={{ margin: 0 }}>{item.detail}</p>}
      <RiskChance a={item.assessment} />
      {item.resolution && <p className="wrap" style={{ margin: 0 }}>{r.resolution}: {item.resolution}</p>}
      {item.actions.length > 0 && (
        <ul className="dlog-list">{item.actions.map((a) => (
          <li key={a.id}><span className="wrap">{a.text}</span> · {a.owner} · {a.due?.slice(0, 10)}{" "}
            <span className={`badge ${STATE_TONE[a.state] ?? ""}`}>{r.states[a.state] ?? a.state}</span>
            {a.escalation > 0 && <span className="badge red"> {r.escalated(a.escalation)}</span>}</li>))}
        </ul>)}
      {item.status === "open" && (
        <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
          <button className="ghost sm" aria-expanded={mode === "act"} onClick={() => setMode(mode === "act" ? "" : "act")}>{r.action}</button>
          <button className="ghost sm" aria-expanded={mode === "close"} onClick={() => setMode(mode === "close" ? "" : "close")}>{r.close}</button>
        </div>)}
      {mode === "act" && (
        <form className="raid-form" onSubmit={(e) => { e.preventDefault(); send(() => api.raidAction(item.key, { text, owner, due: due || null }, scope)); }}>
          <label htmlFor={`text-${id}`}>{r.actionText}</label>
          <input id={`text-${id}`} className="input" value={text} onChange={(e) => setText(e.target.value)} required />
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <label className="row" style={{ gap: 6 }}><span className="muted">{r.owner}</span>
              <input className="input" value={owner} onChange={(e) => setOwner(e.target.value)} required /></label>
            <label className="row" style={{ gap: 6 }}><span className="muted">{r.due}</span>
              <input className="input" type="date" value={due} onChange={(e) => setDue(e.target.value)} /></label>
            <button>{r.assign}</button>
          </div>
        </form>)}
      {mode === "close" && (
        <form className="raid-form" onSubmit={(e) => { e.preventDefault(); send(() => api.closeRaid(item.key, { resolution }, scope)); }}>
          <label htmlFor={`res-${id}`}>{r.resolution}</label>
          <div className="row" style={{ gap: 8 }}>
            <input id={`res-${id}`} className="input" style={{ flex: 1, minWidth: 0 }} value={resolution} onChange={(e) => setResolution(e.target.value)} required />
            <button>{r.closeIt}</button>
          </div>
        </form>)}
      {err && <p style={{ color: "var(--red)", margin: 0 }}>{err}</p>}
    </li>
  );
}

export default function RaidPage() {
  const { lang, t } = useI18n();
  const r = t.rd;
  const { portfolio: scope } = usePlace();
  const [items, setItems] = useState<Item[]>([]);
  const [projects, setProjects] = useState<string[]>([]);
  const [status, setStatus] = useState("open");
  const [err, setErr] = useState("");
  const [form, setForm] = useState({ kind: "assumption", project_id: "", title: "", detail: "", owner: "" });

  const load = async () => {
    try {
      setItems(await api.raid(scope, status === "all" ? undefined : status));
      setProjects((await api.projects(scope)).map((p: any) => p.project_id));
      setErr("");
    } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); }, [lang, scope, status]);  // eslint-disable-line react-hooks/exhaustive-deps
  const add = async (e: React.FormEvent) => {
    e.preventDefault();
    try { await api.addRaid(form); setForm({ ...form, title: "", detail: "" }); await load(); } catch (e2) { setErr(errorText(e2)); }
  };

  return (
    <div className="stack">
      <PageHeader title={t.nav.raid} desc={t.pages.raid}
        actions={<button className="ghost" onClick={load}><Icon.refresh />{t.common2.refresh}</button>} />
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      <div className="row" style={{ gap: 10, flexWrap: "wrap" }} role="group" aria-label={r.show}>
        {["open", "closed", "all"].map((s) => (
          <button key={s} className={status === s ? "sm" : "ghost sm"} aria-pressed={status === s} onClick={() => setStatus(s)}>{r[s as "open" | "closed" | "all"]}</button>))}
      </div>
      <div className="grid cols-2 top">
        {KINDS.map((k) => {
          const mine = items.filter((i) => i.kind === k);
          return (
            <Card key={k} title={`${r.kinds[k]} · ${mine.length}`}>
              {mine.length === 0 ? <p className="muted" style={{ margin: 0 }}>{r.empty}</p> : (
                <ul className="raid-list">{mine.map((i) => <Row key={i.key} item={i} onDone={load} />)}</ul>)}
            </Card>);
        })}
      </div>
      <Card title={r.add}>
        <form className="raid-form" onSubmit={add}>
          <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
            <label className="row" style={{ gap: 6 }}><span className="muted">{r.kind}</span>
              <select id="raid-kind" className="input" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
                {KINDS.map((k) => <option key={k} value={k}>{r.kind1[k]}</option>)}</select></label>
            <label className="row" style={{ gap: 6 }}><span className="muted">{r.project}</span>
              <select id="raid-project" className="input" value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
                <option value="">{r.none}</option>{projects.map((p) => <option key={p} value={p}>{p}</option>)}</select></label>
            <label className="row" style={{ gap: 6 }}><span className="muted">{r.owner}</span>
              <input id="raid-owner" className="input" value={form.owner} onChange={(e) => setForm({ ...form, owner: e.target.value })} /></label>
          </div>
          <label htmlFor="raid-title">{r.title}</label>
          <input id="raid-title" className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
          <label htmlFor="raid-detail">{r.detail}</label>
          <textarea id="raid-detail" className="input" rows={2} value={form.detail} onChange={(e) => setForm({ ...form, detail: e.target.value })} />
          <div><button>{r.save}</button></div>
        </form>
      </Card>
    </div>
  );
}
