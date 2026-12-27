// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Projects: the list by health on the left, one project on the right in three tabs. Schedule has
// its milestones, gates, tasks with their float, and what a late task would do to the finish;
// Risks and issues its RAID items; People the load of whoever works on it. GET /projects, /projects/{id},
// /projects/{id}/what-if (core/projects.py), and the active sprint's forecast
// (GET /projects/{id}/sprint) when one is available.
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, ErrorCard } from "../components/shell";
import { RaidItem, type RaidEntry } from "../components/raid-item";
import { RiskChance } from "../components/risk-chance";
import { SprintForecast } from "../components/sprint-forecast";
import { CostCard } from "../components/cost-card";
import { Select } from "../components/select";

const TONE: Record<string, string> = { healthy: "green", watch: "amber", at_risk: "red",
  pass: "green", conditional: "amber", fail: "red" };
const COLOR: Record<string, string> = { healthy: "var(--green)", watch: "var(--amber)", at_risk: "var(--red)" };

type Tab = "schedule" | "risk" | "people";
const TABS: Tab[] = ["schedule", "risk", "people"];

function Risks({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const { portfolio: scope } = usePlace();
  const [items, setItems] = useState<RaidEntry[] | null>(null);
  const [err, setErr] = useState("");
  const load = async () => {
    try { setItems((await api.raid(scope, "open")).filter((i: RaidEntry) => i.project_id === id)); setErr(""); }
    catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); }, [lang, scope, id]);  // eslint-disable-line react-hooks/exhaustive-deps
  if (err) return <ErrorCard label={t.common.apiError}>{err}</ErrorCard>;
  if (!items) return <p className="muted">{t.sc.loading}</p>;
  return (<>
    {items.length === 0 ? <p className="muted">{t.sc.projects.noRaid}</p>
      : <Card><ul className="raid-list">{items.map((i) => <RaidItem key={i.key} item={i} onDone={load} />)}</ul></Card>}
    <a className="tap-link" href="/raid">{t.sc.projects.addRaid}</a>
  </>);
}

function People({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const w = t.sc.projects;
  const { portfolio: scope } = usePlace();
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.resourceLoad(scope).then((d) => { setData(d); setErr(""); }).catch((e) => setErr(errorText(e))); }, [lang, scope]);
  if (err) return <ErrorCard label={t.common.apiError}>{err}</ErrorCard>;
  if (!data) return <p className="muted">{t.sc.loading}</p>;
  const people = data.resources.filter((p: any) => p.cells.some((c: any) => c.projects[id]));
  return (<>
    <p className="muted">{w.peopleDesc}</p>
    {people.length === 0 && <p className="muted">{w.noPeople}</p>}
    {people.map((p: any) => (
      <div key={p.id} className="agent-row">
        <span><b>{p.id}</b><span className="muted">{p.skill}</span></span>
        <div className="load">
          {p.cells.filter((c: any) => c.pct > 0).map((c: any) => (
            <span key={c.week} className={c.pct > 100 ? "over" : ""} title={`${c.week}: ${c.hours}h`}>
              {c.week.slice(5)}<b>{c.pct}%</b></span>))}
        </div>
      </div>))}
    <a className="tap-link" href="/resources">{w.allPeople}</a>
  </>);
}

function Detail({ id, tab }: { id: string; tab: Tab }) {
  const w = useI18n().t.sc.projects;
  const { lang, t } = useI18n();
  const p = t.pj, o = t.ov;
  const { portfolio: scope } = usePlace();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const [task, setTask] = useState("");
  const [days, setDays] = useState(5);
  const [result, setResult] = useState<any>(null);
  const load = async () => {
    try {
      const got = await api.project(id, scope);
      setD(got); setErr("");
      const open = got.tasks.filter((x: any) => x.percent_complete < 100);
      setTask((cur) => cur || open[0]?.task_id || "");
    } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); setResult(null); }, [lang, scope, id]);  // eslint-disable-line react-hooks/exhaustive-deps
  const check = async () => {
    try { setResult(await api.whatIf(id, task, days, scope)); setErr(""); } catch (e) { setErr(errorText(e)); }
  };
  const open = (d?.tasks ?? []).filter((x: any) => x.percent_complete < 100);
  const slack: number | null = d?.slack_days ?? null;
  const day = (key: string): string | null => d?.milestones.find((m: any) => m.key === key)?.date ?? null;
  return (
    <div className="stack">
      {err && <ErrorCard label={t.common.apiError}>{err.startsWith("404") ? p.notFound : err}</ErrorCard>}
      {d && (<>
        <div>
          <h2 className="big">{slack == null ? w.unknown(id) : slack < 0 ? w.late(id, -slack) : w.ahead(id, slack)}</h2>
          <p className="lede" style={{ marginBottom: 12 }}>{w.line(Math.round(d.percent_complete), day("forecast_finish"), day("deadline"))}</p>
          {d.approvals > 0 && <a className="btn" href={`/case?project=${encodeURIComponent(id)}`}>{w.decide(d.approvals)}</a>}
        </div>
        <nav className="tabs" aria-label={id} style={{ marginBottom: 0 }}>
          {TABS.map((x) => (
            <a key={x} href={`/projects?id=${encodeURIComponent(id)}&tab=${x}`} className={x === tab ? "on" : ""}
              aria-current={x === tab ? "page" : undefined}>{w.tabs[x]}</a>))}
        </nav>
        {tab === "risk" && <Risks id={id} />}
        {tab === "people" && <People id={id} />}
        {tab === "schedule" && (<>
        <div className="grid cols-2 top">
          <Card title={p.milestones} desc={p.milestonesDesc}>
            <ul className="ms-list">
              {d.milestones.map((m: any) => (
                <li key={m.key}><span>{p.ms[m.key]}</span><b>{m.date ?? "–"}</b>
                  {m.late && <span className="badge red">{p.late}</span>}</li>))}
            </ul>
            <h3 className="dlog-sub">{p.gates}</h3>
            {d.gates.length === 0 ? <p className="muted">{p.noGates}</p> : (
              <ul className="ms-list">{d.gates.map((g: any) => (
                <li key={g.gate}><span>{t.sc.gate[g.gate] ?? g.gate}</span>
                  <span className={`badge ${TONE[g.decision] ?? ""}`}>{p.decision[g.decision] ?? g.decision}</span>
                  {g.conditions.length > 0 && <span className="muted wrap">{g.conditions.join("; ")}</span>}</li>))}
              </ul>)}
          </Card>

          <Card title={p.whatIf} desc={p.whatIfDesc}>
            <div className="row" style={{ gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
              <label className="row" style={{ gap: 6 }}><span className="muted">{p.pick}</span>
                <Select className="input" value={task} onChange={(e) => { setTask(e.target.value); setResult(null); }}>
                  {open.map((x: any) => <option key={x.task_id} value={x.task_id}>{x.task_id}</option>)}
                </Select></label>
              <label className="row" style={{ gap: 6 }}><span className="muted">{p.delay}</span>
                <input className="input" style={{ width: 80 }} type="number" min={1} max={365} value={days}
                  onChange={(e) => { setDays(Math.max(1, Number(e.target.value) || 1)); setResult(null); }} /></label>
              <button onClick={check} disabled={!task}>{p.check}</button>
            </div>
            {result && <div className={`insight ${result.past_deadline_days > 0 ? "warn" : "ok"}`} style={{ marginTop: 12 }}>
              {p.result(result.task_id, result.delay_days, result.project_delay_days, result.finish_after, result.past_deadline_days)}
            </div>}
          </Card>
        </div>

        <CostCard c={d.cost} />

        <SprintForecast id={id} />

        <Card title={p.tasks} desc={p.tasksDesc} flush>
          <div className="table-wrap"><table>
            <thead><tr><th>{p.task}</th><th>{p.wbs}</th><th>{p.done}</th><th>{p.remaining}</th><th>{p.deps}</th><th>{p.float}</th></tr></thead>
            <tbody>{d.tasks.map((x: any) => (
              <tr key={x.task_id}>
                <td><b>{x.task_id}</b></td><td>{x.wbs}</td><td>{Math.round(x.percent_complete)}%</td>
                <td>{x.remaining_days ? p.days(x.remaining_days) : <span className="muted">{p.finished}</span>}</td>
                <td>{x.deps.join(", ") || "–"}</td>
                <td>{x.float_days == null ? "–" : p.days(x.float_days)} {x.critical && <span className="badge red">{p.critical}</span>}</td>
              </tr>))}
            </tbody>
          </table></div>
        </Card>
        <Card title={o.why}>
          <div className="row" style={{ gap: 10, flexWrap: "wrap", marginBottom: 8 }}>
            <span className={`badge ${TONE[d.health.band]}`}>{d.health.score} · {o.bands[d.health.band]}</span>
            {d.health.parts.map((pt: any) => (
              <span key={pt.key} className="chip">{o.parts[pt.key]} {pt.points} × {Math.round(pt.weight * 100)}%</span>))}
          </div>
          <div className="row" style={{ gap: 14, flexWrap: "wrap" }}>
            <span>{p.risk}: {d.risk ? <b>{o.sev[d.risk.severity] ?? d.risk.severity}</b> : <span className="muted">{p.noRisk}</span>}</span>
            <a className="tap-link" href="/approvals">{p.approvals}: <b>{d.approvals}</b></a>
            <a className="tap-link" href="/inbox">{p.missed}: <b>{d.missed_commitments}</b></a>
            <a className="tap-link" href="/decisions">{p.decisions}</a>
          </div>
          {d.risk?.signal && <p className="muted wrap" style={{ margin: "8px 0 0" }}>{d.risk.signal}</p>}
          <RiskChance a={d.risk?.assessment} />
        </Card>

        </>)}
      </>)}
    </div>
  );
}

function Projects() {
  const params = useSearchParams();
  const { lang, t } = useI18n();
  const w = t.sc.projects;
  const { portfolio: scope } = usePlace();
  const [rows, setRows] = useState<any[] | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.projects(scope).then((r) => { setRows(r); setErr(""); }).catch((e) => setErr(errorText(e))); }, [lang, scope]);
  const id = params.get("id") || rows?.[0]?.project_id;  // the least healthy one first
  const asked = params.get("tab") as Tab;
  const tab = TABS.includes(asked) ? asked : "schedule";
  return (
    <div>
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      <div className="pj-layout">
        <div>
          <h1 className="mid">{w.list}</h1>
          <nav className="pj-list" aria-label={w.list}>
            {(rows ?? []).map((r) => (
              <a key={r.project_id} href={`/projects?id=${encodeURIComponent(r.project_id)}&tab=${tab}`}
                className={r.project_id === id ? "on" : ""} aria-current={r.project_id === id ? "page" : undefined}>
                <b>{r.project_id}</b>
                <span className={r.slack_days != null && r.slack_days < 0 ? "bad small" : "muted"}>{w.short(r.slack_days)}</span></a>))}
          </nav>
        </div>
        <div style={{ minWidth: 0 }}>{id && <Detail id={id} tab={tab} />}</div>
      </div>
      <nav className="more-links"><a href="/raid">{w.allRaid}</a><a href="/resources">{w.allPeople}</a></nav>
    </div>
  );
}

export default function ProjectsPage() {
  return <Suspense><Projects /></Suspense>;
}
