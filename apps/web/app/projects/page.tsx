"use client";
// Projects (UI/UX phase 2): the list by health, and one project's milestones, gates, tasks with
// their float, and what a late task would do to the finish. GET /projects, /projects/{id},
// /projects/{id}/what-if (core/projects.py), and the active sprint's forecast
// (GET /projects/{id}/sprint) when one is available.
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, PageHeader, ErrorCard } from "../components/shell";
import { Icon } from "../components/icons";
import { ChanceBadge, RiskChance } from "../components/risk-chance";
import { SprintForecast } from "../components/sprint-forecast";
import { CostCard } from "../components/cost-card";

const TONE: Record<string, string> = { healthy: "green", watch: "amber", at_risk: "red",
  pass: "green", conditional: "amber", fail: "red" };
const COLOR: Record<string, string> = { healthy: "var(--green)", watch: "var(--amber)", at_risk: "var(--red)" };

function List() {
  const { lang, t } = useI18n();
  const p = t.pj, o = t.ov;
  const { portfolio: scope } = usePlace();
  const [rows, setRows] = useState<any[] | null>(null);
  const [err, setErr] = useState("");
  const load = async () => { try { setRows(await api.projects(scope)); setErr(""); } catch (e) { setErr(errorText(e)); } };
  useEffect(() => { load(); }, [lang, scope]);  // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="stack">
      <PageHeader title={t.nav.projects} desc={t.pages.projects}
        actions={<button className="ghost" onClick={load}><Icon.refresh />{t.common2.refresh}</button>} />
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      <Card title={p.list} desc={p.listDesc} flush>
        <div className="table-wrap"><table>
          <thead><tr><th>{o.project}</th><th>{o.score}</th><th>{o.progress}</th><th>{o.finish}</th>
            <th>{p.risk}</th><th>{p.approvals}</th></tr></thead>
          <tbody>{(rows ?? []).map((r) => (
            <tr key={r.project_id}>
              <td><a className="tap-link" href={`/projects?id=${encodeURIComponent(r.project_id)}`}><b>{r.project_id}</b></a></td>
              <td><span className={`badge ${TONE[r.health.band]}`}>{r.health.score} · {o.bands[r.health.band]}</span></td>
              <td style={{ minWidth: 110 }}>
                <div className="bar-track"><span className="bar-fill" style={{ width: `${r.percent_complete}%`, background: COLOR[r.health.band] }} /></div>
                <span className="muted">{Math.round(r.percent_complete)}%</span>
              </td>
              <td className="wrap">{r.forecast_finish ?? "–"} / {r.deadline ?? "–"}<br />
                <span className={r.slack_days != null && r.slack_days < 0 ? "badge red" : "muted"}>{o.slack(r.slack_days)}</span></td>
              <td>{r.risk ? <span className={`badge ${r.risk.severity === "high" || r.risk.severity === "critical" ? "red" : "amber"}`}>{o.sev[r.risk.severity] ?? r.risk.severity}</span> : <span className="muted">{p.noRisk}</span>} <ChanceBadge a={r.risk?.assessment} /></td>
              <td>{r.approvals}</td>
            </tr>))}
          </tbody>
        </table></div>
      </Card>
    </div>
  );
}

function Detail({ id }: { id: string }) {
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
  return (
    <div className="stack">
      <PageHeader title={id} desc={t.pages.projects}
        actions={<a className="tap-link" href="/projects">← {p.back}</a>} />
      {err && <ErrorCard label={t.common.apiError}>{err.startsWith("404") ? p.notFound : err}</ErrorCard>}
      {d && (<>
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
                <li key={g.gate}><span>{g.gate}</span>
                  <span className={`badge ${TONE[g.decision] ?? ""}`}>{p.decision[g.decision] ?? g.decision}</span>
                  {g.conditions.length > 0 && <span className="muted wrap">{g.conditions.join("; ")}</span>}</li>))}
              </ul>)}
          </Card>

          <Card title={p.whatIf} desc={p.whatIfDesc}>
            <div className="row" style={{ gap: 10, flexWrap: "wrap", alignItems: "flex-end" }}>
              <label className="row" style={{ gap: 6 }}><span className="muted">{p.pick}</span>
                <select className="input" value={task} onChange={(e) => { setTask(e.target.value); setResult(null); }}>
                  {open.map((x: any) => <option key={x.task_id} value={x.task_id}>{x.task_id}</option>)}
                </select></label>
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

        {d.probabilistic && <BurnUp f={d.probabilistic} />}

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
      </>)}
    </div>
  );
}

function BurnUp({ f }: { f: any }) {
  const { t } = useI18n();
  const m = t.pj.mc;
  const pct = Math.round(f.chance_all * 100);
  return (
    <Card title={m.title} desc={m.desc(f.runs, f.profiles_at)}>
      <ul className="ms-list">
        <li><span>{m.chance}</span><b>{pct}%</b>
          <span className={`badge ${pct >= 80 ? "green" : pct >= 50 ? "amber" : "red"}`}>{m.of(f.open, f.deadline)}</span></li>
        <li><span>{m.p50Count}</span><b>{m.tasks(f.p50_count, f.open)}</b></li>
        <li><span>{m.p80Count}</span><b>{m.tasks(f.p80_count, f.open)}</b></li>
        <li><span>{m.p50Finish}</span><b>{f.p50_finish ?? m.notReached}</b></li>
        <li><span>{m.p80Finish}</span><b>{f.p80_finish ?? m.notReached}</b></li>
      </ul>
      <p className="muted wrap" style={{ margin: "8px 0 0" }}>{m.source(f.source)}</p>
    </Card>
  );
}

function Projects() {
  const id = useSearchParams().get("id");
  return id ? <Detail id={id} /> : <List />;
}

export default function ProjectsPage() {
  return <Suspense><Projects /></Suspense>;
}
