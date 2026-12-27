// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Resource load (UI/UX phase 4): each person's load by week, from A3's plan for this portfolio,
// other portfolios' bookings and calendar time, against weekly capacity. GET /resources/load
// (core/resources.py); "Run A3 again" is POST /allocate.
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, PageHeader, ErrorCard } from "../components/shell";
import { Icon } from "../components/icons";

type Cell = { week: string; projects: Record<string, number>; other: number; other_projects: Record<string, number>; calendar: number; hours: number; pct: number; band: string };
type Person = { id: string; skill: string; capacity: number; cells: Cell[]; hours_here: number; peak_pct: number; weeks_over: number };
type Load = {
  weeks: string[]; resources: Person[]; allocated_at: string | null; calendar: boolean;
  unstaffed: { project_id: string; skill: string; hours: number; reason: string }[];
};
const BANDS = ["over", "full", "busy", "light", "free"];

export default function ResourcesPage() {
  const { lang, t } = useI18n();
  const r = t.rs;
  const { portfolio: scope } = usePlace();
  const [data, setData] = useState<Load | null>(null);
  const [pick, setPick] = useState<{ person: string; week: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const load = async () => {
    try { setData(await api.resourceLoad(scope)); setErr(""); } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); setPick(null); }, [lang, scope]);  // eslint-disable-line react-hooks/exhaustive-deps
  const rerun = async () => {
    setBusy(true);
    try { await api.allocate(scope); await load(); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };

  const person = data?.resources.find((p) => p.id === pick?.person);
  const cell = person?.cells.find((c) => c.week === pick?.week);
  const anyOver = data?.resources.some((p) => p.weeks_over > 0);

  return (
    <div className="stack">
      <PageHeader title={t.nav.resources} desc={t.pages.resources}
        actions={<>
          <button className="ghost" onClick={rerun} disabled={busy}>{busy ? r.running : r.rerun}</button>
          <button className="ghost" onClick={load}><Icon.refresh />{t.common2.refresh}</button>
        </>} />
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}

      <Card title={r.heatmap} desc={r.heatmapDesc} flush>
        <div className="table-wrap">
          <table className="heatmap">
            <thead><tr><th>{r.person}</th>{(data?.weeks ?? []).map((w) => <th key={w}>{w.slice(5)}</th>)}</tr></thead>
            <tbody>{(data?.resources ?? []).map((p) => (
              <tr key={p.id}>
                <th scope="row" className="hm-person">
                  <b>{p.id}</b> <span className="muted">{p.skill} · {r.capacity(p.capacity)}</span><br />
                  <span className={p.weeks_over ? "badge red" : "muted"}>{r.peak(p.peak_pct, p.weeks_over)}</span>
                </th>
                {p.cells.map((c) => {
                  const on = pick?.person === p.id && pick?.week === c.week;
                  return (
                    <td key={c.week} className="hm-td">
                      <button className={`hm-cell hm-${c.band}${on ? " on" : ""}`} aria-pressed={on}
                        aria-label={`${p.id} ${c.week}: ${c.pct}% (${r.bands[c.band]})`}
                        onClick={() => setPick(on ? null : { person: p.id, week: c.week })}>
                        {c.pct ? `${c.pct}%` : ""}
                      </button>
                    </td>);
                })}
              </tr>))}
            </tbody>
          </table>
        </div>
        <div className="hm-foot">
          <div className="row hm-legend" aria-label={r.legend}>
            {BANDS.map((b) => <span key={b} className="row" style={{ gap: 6 }}><span className={`hm-swatch hm-${b}`} />{r.bands[b]}</span>)}
          </div>
          {cell && person ? (
            <div className="insight">
              <b>{person.id} · {cell.week}</b> {r.total(cell.hours, cell.pct)}
              <ul className="dlog-list" style={{ marginTop: 6 }}>
                {Object.entries(cell.projects).map(([pid, h]) => <li key={pid}>{r.here}: {pid} {r.hours(h)}</li>)}
                {Object.entries(cell.other_projects).map(([pid, h]) => <li key={pid}>{r.other}: {pid} {r.hours(h)}</li>)}
                {cell.calendar > 0 && <li>{r.calendar}: {r.hours(cell.calendar)}</li>}
              </ul>
            </div>
          ) : <p className="muted" style={{ margin: 0 }}>{r.pick}</p>}
          {anyOver && <div className="insight warn">{r.overNote}</div>}
          <p className="muted" style={{ margin: 0 }}>{data ? r.planned(data.allocated_at) : ""}{data && !data.calendar ? ` ${r.noCalendar}` : ""}</p>
        </div>
      </Card>

      <Card title={r.unstaffed} desc={r.unstaffedDesc}>
        {data && !data.unstaffed.length ? <p className="muted" style={{ margin: 0 }}>{r.noUnstaffed}</p> : (
          <ul className="dlog-list">{(data?.unstaffed ?? []).map((u, i) => (
            <li key={i}><b>{u.project_id}</b> · {u.skill} · {r.hours(u.hours)} <span className="muted">({r.reason[u.reason] ?? u.reason})</span></li>))}
          </ul>)}
      </Card>
    </div>
  );
}
