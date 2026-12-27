// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// First screens by role (UI/UX phase 4). The overview opens on the PMO's view; an executive, a
// project manager and an administrator each get a shorter screen built from the same records:
// GET /overview, /projects/{id}, /raid, /budgets, /system, /stop, /integrations, /guardrails.
// The choice is kept per browser and can be linked as /?view=executive|pmo|pm|admin.
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, ErrorCard } from "./shell";
import { Select } from "./select";

export const VIEWS = ["executive", "pmo", "pm", "admin"] as const;
export type View = (typeof VIEWS)[number];
const VIEW_KEY = "ma-pmo.view";
const PM_KEY = "ma-pmo.view.project";
const TONE: Record<string, string> = { healthy: "green", watch: "amber", at_risk: "red" };

function stored(key: string): string {
  try { return localStorage.getItem(key) || ""; } catch { return ""; }
}
function keep(key: string, value: string) {
  try { localStorage.setItem(key, value); } catch { /* private mode */ }
}

/** The view from ?view=, else the one this browser used last, else the PMO's. */
export function useView(): [View, (v: View) => void] {
  const [view, setView] = useState<View>("pmo");
  useEffect(() => {
    const asked = new URLSearchParams(window.location.search).get("view") || stored(VIEW_KEY);
    if ((VIEWS as readonly string[]).includes(asked)) setView(asked as View);
  }, []);
  const choose = (v: View) => { setView(v); keep(VIEW_KEY, v); };
  return [view, choose];
}

export function ViewSwitch({ view, onChange }: { view: View; onChange: (v: View) => void }) {
  const { t } = useI18n();
  return (
    <div className="row view-switch" role="group" aria-label={t.roles.label}>
      {VIEWS.map((v) => (
        <button key={v} className={view === v ? "sm" : "ghost sm"} aria-pressed={view === v}
          onClick={() => onChange(v)}>{t.roles.views[v]}</button>))}
    </div>
  );
}

type Overview = any;

function Budget({ budget }: { budget: any }) {
  const { t } = useI18n();
  const m = budget?.month;
  if (!m) return <span className="muted">{t.roles.noBudget}</span>;
  const pct = m.limit_usd ? Math.round((m.spent_usd / m.limit_usd) * 100) : null;
  return (
    <span>
      <b>${m.spent_usd?.toFixed(2)}</b>{m.limit_usd ? ` / $${m.limit_usd}` : ""}{" "}
      {pct != null && <span className={`badge ${pct >= 100 ? "red" : m.warn_usd && m.spent_usd >= m.warn_usd ? "amber" : "green"}`}>{pct}%</span>}
    </span>
  );
}

export function ExecutiveView({ data }: { data: Overview | null }) {
  const { lang, t } = useI18n();
  const v = t.roles, o = t.ov;
  const [budget, setBudget] = useState<any>(null);
  useEffect(() => { api.budgets().then(setBudget).catch(() => setBudget(null)); }, [lang]);
  if (!data) return null;
  const late = data.projects.filter((p: any) => p.slack_days != null && p.slack_days < 0);
  const a = data.attention;
  return (
    <div className="grid cols-2 top">
      <Card title={v.decide} desc={v.decideDesc}>
        <ul className="dlog-list">
          <li><a className="tap-link" href="/approvals">{o.approvalsItem(a.approvals.waiting, a.approvals.late, a.approvals.oldest_days)}</a></li>
          {a.risks.filter((r: any) => r.severity === "high" || r.severity === "critical").map((r: any) => (
            <li key={r.project_id}>{o.riskItem(r.project_id, o.sev[r.severity] ?? r.severity)}</li>))}
          {a.commitments.length > 0 && <li><a className="tap-link" href="/inbox">{v.missed(a.commitments.length)}</a></li>}
        </ul>
      </Card>
      <Card title={v.deadlines} desc={v.deadlinesDesc}>
        {late.length === 0 ? <div className="insight ok">{v.onTime}</div> : (
          <ul className="dlog-list">{late.map((p: any) => (
            <li key={p.project_id}><a className="tap-link" href={`/projects?id=${encodeURIComponent(p.project_id)}`}><b>{p.project_id}</b></a>{" "}
              {v.lateBy(-p.slack_days, p.forecast_finish, p.deadline)}{" "}
              <span className={`badge ${TONE[p.health.band]}`}>{p.health.score} · {o.bands[p.health.band]}</span></li>))}
          </ul>)}
      </Card>
      <Card title={v.spend} desc={v.spendDesc}>
        <Budget budget={budget} /> <a className="tap-link" href="/costs">{v.openCosts}</a>
      </Card>
    </div>
  );
}

export function PmView({ data }: { data: Overview | null }) {
  const { lang, t } = useI18n();
  const v = t.roles, o = t.ov, p = t.pj;
  const { portfolio: scope } = usePlace();
  const ids: string[] = (data?.projects ?? []).map((x: any) => x.project_id);
  const [pid, setPid] = useState("");
  const [d, setD] = useState<any>(null);
  const [items, setItems] = useState<any[]>([]);
  const [err, setErr] = useState("");
  useEffect(() => {
    if (!ids.length) return;
    const saved = stored(PM_KEY);
    setPid((cur) => cur && ids.includes(cur) ? cur : ids.includes(saved) ? saved : ids[0]);
  }, [ids.join(",")]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!pid) return;
    Promise.all([api.project(pid, scope), api.raid(scope, "open")])
      .then(([got, raid]) => { setD(got); setItems(raid.filter((i: any) => i.project_id === pid)); setErr(""); })
      .catch((e) => setErr(errorText(e)));
  }, [pid, scope, lang]);
  const pick = (id: string) => { setPid(id); keep(PM_KEY, id); };
  const actions = items.flatMap((i) => i.actions.map((a: any) => ({ ...a, item: i.title })));
  return (
    <div className="stack">
      <label className="row" style={{ gap: 8 }}><span className="muted">{v.myProject}</span>
        <Select className="input" value={pid} onChange={(e) => pick(e.target.value)}>
          {ids.map((id) => <option key={id} value={id}>{id}</option>)}</Select></label>
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      {d && (
        <div className="grid cols-2 top">
          <Card title={pid} actions={<a className="tap-link" href={`/projects?id=${encodeURIComponent(pid)}`}>{p.openProject}</a>}>
            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <span className={`badge ${TONE[d.health.band]}`}>{d.health.score} · {o.bands[d.health.band]}</span>
              <span>{Math.round(d.percent_complete)}%</span><span className="muted">SPI {d.spi ?? "–"}</span>
              <span className={d.slack_days != null && d.slack_days < 0 ? "badge red" : "muted"}>{o.slack(d.slack_days)}</span>
            </div>
            <ul className="ms-list" style={{ marginTop: 10 }}>
              {d.milestones.map((m: any) => (
                <li key={m.key}><span>{p.ms[m.key]}</span><b>{m.date ?? "–"}</b>{m.late && <span className="badge red">{p.late}</span>}</li>))}
            </ul>
          </Card>
          <Card title={v.openItems(items.length)} actions={<a className="tap-link" href="/raid">{t.nav.raid}</a>}>
            {items.length === 0 ? <p className="muted" style={{ margin: 0 }}>{t.rd.empty}</p> : (
              <ul className="dlog-list">{items.map((i) => <li key={i.key}><span className="chip">{t.rd.kind1[i.kind]}</span> {i.title}</li>)}</ul>)}
            <h3 className="dlog-sub">{v.actions}</h3>
            {actions.length === 0 ? <p className="muted" style={{ margin: 0 }}>{t.rd.noActions}</p> : (
              <ul className="dlog-list">{actions.map((a: any) => (
                <li key={a.id}>{a.text} · {a.owner} · {a.due?.slice(0, 10)} <span className="badge">{t.rd.states[a.state] ?? a.state}</span></li>))}
              </ul>)}
          </Card>
        </div>)}
    </div>
  );
}

export function AdminView({ data }: { data: Overview | null }) {
  const { lang, t } = useI18n();
  const v = t.roles;
  const [s, setS] = useState<any>({});
  const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api.system(), api.stop(), api.integrations(), api.budgets(), api.guardrailLog({ limit: 200 })])
      .then(([system, stop, integrations, budget, checks]) => { setS({ system, stop, integrations, budget, checks }); setErr(""); })
      .catch((e) => setErr(errorText(e)));
  }, [lang]);
  const checks: any[] = s.checks ?? [];
  const applied = checks.filter((c) => c.decision !== "allow").length;
  const observed = checks.filter((c) => c.decision === "allow" && c.outcome !== "allow").length;
  const active = (s.integrations ?? []).filter((i: any) => i.active).length;
  const stopped = s.stop && (s.stop.all || s.stop.agents?.length || s.stop.notifiers?.length);
  return (
    <div className="stack">
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}
      <div className="grid cols-2 top">
        <Card title={v.system}>
          <ul className="dlog-list">
            <li>{v.version}: <b>{s.system?.version ?? "–"}</b></li>
            <li>{v.auth}: <span className={`badge ${s.system?.auth?.mode === "off" ? "amber" : "green"}`}>{s.system?.auth?.mode ?? "–"}</span></li>
            <li>{v.stop}: {stopped ? <span className="badge red">{v.stopped}</span> : <span className="badge green">{v.running}</span>}</li>
            <li>{v.tracing}: {s.system?.tracing?.enabled ? v.on : v.off} · {v.calendar}: {s.system?.calendar?.configured ? v.on : v.off}</li>
          </ul>
        </Card>
        <Card title={v.guardrails} desc={v.guardrailsDesc(checks.length)} actions={<a className="tap-link" href="/guardrails">{t.nav.guardrails}</a>}>
          <ul className="dlog-list">
            <li>{v.applied(applied)}</li>
            <li>{v.observed(observed)} <a className="tap-link" href="/policy">{t.nav.policy}</a></li>
          </ul>
        </Card>
        <Card title={v.spend} actions={<a className="tap-link" href="/costs">{v.openCosts}</a>}><Budget budget={s.budget} /></Card>
        <Card title={v.integrations} actions={<a className="tap-link" href="/integrations">{t.nav.integrations}</a>}>
          <p style={{ margin: 0 }}>{v.integrationsActive(active, (s.integrations ?? []).length)}</p>
          {data && <p className="muted" style={{ margin: "6px 0 0" }}><a className="tap-link" href="/approvals">{t.ov.approvals}</a>: {t.ov.approvalsItem(data.attention.approvals.waiting, data.attention.approvals.late, data.attention.approvals.oldest_days)}</p>}
        </Card>
      </div>
    </div>
  );
}
