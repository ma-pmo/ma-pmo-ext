// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// The organisation screen's usage and retention cards (roadmap 18 step 3).
import { useEffect, useState } from "react";
import { api, problemsOf } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { Card } from "../components/shell";
import { Select } from "../components/select";
import { useAsk } from "../components/ask";

type UsageMonth = { month: string; runs: number; calls: number; tokens: number; usd: number; unpriced: number; usd_outside_runs: number };
type Usage = {
  months: string[]; total_usd: number;
  workspaces: { workspace: string; name: string; months: UsageMonth[]; total: Omit<UsageMonth, "month"> }[];
};

// What each workspace ran and spent, month by month (organisation admins), with a CSV download.
export function UsageCard() {
  const { lang, t } = useI18n();
  const o = t.orgp;
  const [months, setMonths] = useState(6);
  const [data, setData] = useState<Usage | null>(null);
  useEffect(() => { api.orgUsage(months).then(setData).catch(() => setData(null)); }, [months, lang]);
  if (!data) return null;
  const usd = (v: number) => `$${v.toFixed(2)}`;
  const download = async () => {
    const text = await api.orgUsageCsv(months);
    const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `ma-pmo-usage-${data.months[0]}-${data.months[data.months.length - 1]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <Card title={o.usage} desc={o.usageDesc(usd(data.total_usd))} flush
      actions={<div className="row" style={{ gap: 6 }}>
        <Select className="input" value={months} aria-label={o.months} onChange={(e) => setMonths(Number(e.target.value))}>
          {[3, 6, 12].map((m) => <option key={m} value={m}>{o.lastMonths(m)}</option>)}
        </Select>
        <button className="sm ghost" onClick={download}>CSV</button>
      </div>}>
      <div className="table-wrap">
        <table className="org-table">
          <thead>
            <tr><th>{o.workspace}</th>{data.months.map((m) => <th key={m} className="num">{m}</th>)}
              <th className="num">{o.total}</th><th className="num">{o.runs}</th><th className="num">{o.tokens}</th></tr>
          </thead>
          <tbody>{data.workspaces.map((w) => (
            <tr key={w.workspace}>
              <td><b>{w.name}</b> <span className="muted">{w.workspace}</span></td>
              {w.months.map((m) => (
                <td key={m.month} className="num" title={o.monthTip(m.runs, m.calls, usd(m.usd_outside_runs))}>
                  {m.calls ? usd(m.usd) : <span className="muted">–</span>}
                </td>
              ))}
              <td className="num"><b>{usd(w.total.usd)}</b>
                {w.total.unpriced > 0 && <span className="muted"> · {o.unpriced(w.total.unpriced)}</span>}</td>
              <td className="num">{w.total.runs}</td>
              <td className="num">{w.total.tokens.toLocaleString()}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <div className="card-body muted">{o.outside}</div>
    </Card>
  );
}

type Retention = {
  periods: Record<string, number | null>; min_days: number; kinds: string[];
  due: Record<string, { days: number | null; rows: number; before: string | null }>;
};

// How long one workspace keeps its audit records; preview and delete what is past it (admins).
export function RetentionCard({ ws }: { ws: string }) {
  const { lang, t } = useI18n();
  const o = t.orgp;
  const ask = useAsk();
  const [data, setData] = useState<Retention | null>(null);
  const [form, setForm] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = () => api.retention(ws).then((d: Retention) => {
    setData(d);
    setForm(Object.fromEntries(d.kinds.map((k) => [k, d.periods[k] == null ? "" : String(d.periods[k])])));
  }).catch(() => setData(null));
  useEffect(() => { setMsg(""); setErr(""); load(); }, [ws, lang]);  // eslint-disable-line react-hooks/exhaustive-deps
  if (!ws || !data) return null;
  const due = Object.values(data.due).reduce((n, d) => n + d.rows, 0);
  const act = async (f: () => Promise<string>) => {
    setBusy(true); setErr(""); setMsg("");
    try { setMsg(await f()); await load(); } catch (e) { setErr(problemsOf(e).join(" ")); } finally { setBusy(false); }
  };
  const save = () => act(async () => {
    const periods = Object.fromEntries(data.kinds.map((k) => [k, form[k]?.trim() ? Number(form[k]) : null]));
    await api.setRetention(ws, periods);
    return o.saved;
  });
  const purge = async () => {
    if (!(await ask({ title: o.deleteNow(due), body: o.confirmDelete(ws, due), yes: o.deleteNow(due) }))) return;
    act(async () => {
      const r = await api.applyRetention(ws, false);
      const kinds = r.kinds as Record<string, { deleted: number }>;
      return o.deleted(Object.values(kinds).reduce((n, k) => n + k.deleted, 0));
    });
  };
  return (
    <Card title={o.retention(ws)} desc={o.retentionDesc(data.min_days)} flush>
      {err && <div className="card-body"><span className="badge red">{err}</span></div>}
      <div className="table-wrap">
        <table className="org-table">
          <thead><tr><th>{o.record}</th><th>{o.keepDays}</th><th className="num">{o.pastIt}</th></tr></thead>
          <tbody>{data.kinds.map((k) => (
            <tr key={k}>
              <td>{o.kinds[k] ?? k}</td>
              <td><input className="input" style={{ width: 120 }} inputMode="numeric" value={form[k] ?? ""} placeholder={o.forever}
                aria-label={`${o.keepDays}: ${o.kinds[k] ?? k}`} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></td>
              <td className="num">{data.due[k]?.days == null ? <span className="muted">–</span> : data.due[k].rows.toLocaleString()}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
      <div className="row card-foot" style={{ gap: 8, flexWrap: "wrap" }}>
        <button disabled={busy} onClick={save}>{o.saveRetention}</button>
        <button className="ghost" disabled={busy || due === 0} onClick={purge}>{o.deleteNow(due)}</button>
        {msg && <span className="muted">{msg}</span>}
      </div>
      <div className="card-body muted">{o.neverDeleted}</div>
    </Card>
  );
}
