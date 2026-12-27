// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// One item of the RAID log, with its actions: assign one, or close the item.
import { useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { RiskChance, type Assessment } from "./risk-chance";
import { DateInput } from "./date-input";

const STATE_TONE: Record<string, string> = { active: "accent", conditional: "", satisfied: "green", violated: "red" };

export type RaidEntry = {
  key: string; kind: string; project_id: string; title: string; detail: string; owner: string;
  assessment?: Assessment | null;
  status: string; resolution: string; source: string; cleared: boolean;
  actions: { id: string; text: string; owner: string; due: string; state: string; escalation: number }[];
};

export function RaidItem({ item, onDone }: { item: RaidEntry; onDone: () => void }) {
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
        <div className="actions-end">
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
              <DateInput value={due} onChange={(v) => setDue(v)} /></label>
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
