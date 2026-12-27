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
import { RaidItem, type RaidEntry } from "../components/raid-item";
import { Select } from "../components/select";
import { Refresh } from "../components/menu";

const KINDS = ["risk", "assumption", "issue", "dependency"];

export default function RaidPage() {
  const { lang, t } = useI18n();
  const r = t.rd;
  const { portfolio: scope } = usePlace();
  const [items, setItems] = useState<RaidEntry[]>([]);
  const [projects, setProjects] = useState<string[]>([]);
  const [status, setStatus] = useState("open");
  const [err, setErr] = useState("");
  const [form, setForm] = useState({ kind: "assumption", project_id: "", title: "", detail: "", owner: "" });

  const [adding, setAdding] = useState(false);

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
    try { await api.addRaid(form); setAdding(false); setForm({ ...form, title: "", detail: "" }); await load(); } catch (e2) { setErr(errorText(e2)); }
  };

  return (
    <div className="stack">
      <PageHeader title={t.nav.raid} desc={t.pages.raid}
        actions={<>
          <Refresh onClick={load} />
          <button aria-expanded={adding} onClick={() => setAdding(!adding)}>{r.add}</button>
        </>} />
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      {adding && (
        <Card title={r.add}>
          <form className="raid-form" onSubmit={add}>
            <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
              <label className="row" style={{ gap: 6 }}><span className="muted">{r.kind}</span>
                <Select id="raid-kind" className="input" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
                  {KINDS.map((k) => <option key={k} value={k}>{r.kind1[k]}</option>)}</Select></label>
              <label className="row" style={{ gap: 6 }}><span className="muted">{r.project}</span>
                <Select id="raid-project" className="input" value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
                  <option value="">{r.none}</option>{projects.map((p) => <option key={p} value={p}>{p}</option>)}</Select></label>
              <label className="row" style={{ gap: 6 }}><span className="muted">{r.owner}</span>
                <input id="raid-owner" className="input" value={form.owner} onChange={(e) => setForm({ ...form, owner: e.target.value })} /></label>
            </div>
            <label htmlFor="raid-title">{r.title}</label>
            <input id="raid-title" className="input" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
            <label htmlFor="raid-detail">{r.detail}</label>
            <textarea id="raid-detail" className="input" rows={2} value={form.detail} onChange={(e) => setForm({ ...form, detail: e.target.value })} />
            <div className="actions-end"><button type="button" className="ghost" onClick={() => setAdding(false)}>{t.sc.controls.cancel}</button><button>{r.save}</button></div>
          </form>
        </Card>)}
      <div className="seg" role="group" aria-label={r.show}>
        {["open", "closed", "all"].map((s) => (
          <button key={s} className={status === s ? "on" : ""} aria-pressed={status === s} onClick={() => setStatus(s)}>{r[s as "open" | "closed" | "all"]}</button>))}
      </div>
      <div className="grid cols-2 top">
        {KINDS.map((k) => {
          const mine = items.filter((i) => i.kind === k);
          return (
            <Card key={k} title={`${r.kinds[k]} · ${mine.length}`}>
              {mine.length === 0 ? <p className="muted" style={{ margin: 0 }}>{r.empty}</p> : (
                <ul className="raid-list">{mine.map((i) => <RaidItem key={i.key} item={i} onDone={load} />)}</ul>)}
            </Card>);
        })}
      </div>
    </div>
  );
}
