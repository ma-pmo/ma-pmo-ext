// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Overview (UI/UX phase 1): which projects need the PMO, and why. GET /overview; the health score
// is arithmetic on recorded facts (core/overview.py) and every part shows its source.
import { Fragment, useEffect, useState } from "react";
import { api, errorText } from "./lib/api";
import { useI18n } from "./lib/i18n";
import { usePlace } from "./lib/place";
import { Card, PageHeader, ErrorCard } from "./components/shell";
import { Icon } from "./components/icons";
import { AdminView, ExecutiveView, PmView, ViewSwitch, useView } from "./components/role-views";

type Part = { key: string; value: any; points: number; weight: number; source: string };
type Project = {
  project_id: string; status: string; percent_complete: number; spi: number | null;
  deadline: string | null; forecast_finish: string | null; slack_days: number | null;
  health: { score: number; band: string; parts: Part[] };
};
type Overview = {
  counts: { projects: number; healthy: number; watch: number; at_risk: number };
  attention: {
    late: { project_id: string; slack_days: number | null; deadline: string | null; tolerance: string[] }[];
    resources: { project_id: string; unstaffed_pct: number }[];
    overloads: string[];
    approvals: { waiting: number; late: number; oldest_days: number | null };
    risks: { project_id: string; severity: string; signal: string; assessment?: { probability: number } | null }[];
    commitments: { id: string; project_id: string; consequent: string; debtor: string }[];
  };
  projects: Project[];
};

const TONE: Record<string, string> = { healthy: "green", watch: "amber", at_risk: "red" };
const COLOR: Record<string, string> = { healthy: "var(--green)", watch: "var(--amber)", at_risk: "var(--red)" };

function shown(key: string, value: any, t: ReturnType<typeof useI18n>["t"]): string {
  const o = t.ov;
  if (key === "schedule") return `SPI ${value.spi ?? "–"} · ${o.slack(value.slack_days)}`;
  if (key === "risk") return value === "none" ? o.none : o.sev[value] ?? value;
  if (key === "resources") return `${value}%`;
  return `${o.approvals} ${value.approvals} · ${o.commitments} ${value.missed_commitments}`;
}

export default function OverviewPage() {
  const { lang, t } = useI18n();
  const o = t.ov;
  const { portfolio: scope } = usePlace();
  const [data, setData] = useState<Overview | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [view, setView] = useView();

  const load = async () => {
    try { setData(await api.overview(scope)); setErr(""); } catch (e) { setErr(errorText(e)); }
  };
  useEffect(() => { load(); }, [lang, scope]);  // eslint-disable-line react-hooks/exhaustive-deps

  const a = data?.attention;
  const groups = a ? [
    { key: "late", title: o.late, href: "/projects", items: a.late.map((l) =>
      l.slack_days != null && l.slack_days < 0 ? o.lateItem(l.project_id, l.slack_days, l.deadline)
        : o.toleranceItem(l.project_id)) },
    { key: "risks", title: o.risks, href: "/raid", items: a.risks.map((r) => o.riskItem(r.project_id, o.sev[r.severity] ?? r.severity)
        + (r.assessment ? ` · ${Math.round(r.assessment.probability * 100)}%` : "")) },
    { key: "approvals", title: o.approvals, href: "/approvals", count: a.approvals.waiting,
      items: a.approvals.waiting ? [o.approvalsItem(a.approvals.waiting, a.approvals.late, a.approvals.oldest_days)] : [] },
    { key: "commitments", title: o.commitments, href: "/inbox",
      items: a.commitments.map((c) => o.commitmentItem(c.project_id || "–", c.consequent, c.debtor)) },
    { key: "resources", title: o.resources, href: "/resources",
      items: [...a.resources.map((r) => o.resourceItem(r.project_id, r.unstaffed_pct)), ...a.overloads] },
  ] : [];
  const urgent = groups.filter((g) => g.items.length);

  return (
    <div className="stack">
      <PageHeader title={t.nav.overview} desc={t.pages.overview}
        actions={<button className="ghost" onClick={load}><Icon.refresh />{t.common2.refresh}</button>} />
      <ViewSwitch view={view} onChange={setView} />
      {err && <ErrorCard label={t.common.apiError}>{err}</ErrorCard>}

      {/* one compact row, so what needs attention stays on a phone's first screen */}
      <div className="card ov-counts">
        {([[o.projects, data?.counts.projects, ""], [o.healthy, data?.counts.healthy, "green"],
           [o.watch, data?.counts.watch, "amber"], [o.atRisk, data?.counts.at_risk, "red"]] as const)
          .map(([label, n, tone]) => (
            <div key={label}>
              <span className="ov-num">{n ?? "–"}</span>
              <span className="muted">{tone && <span className={`dot ${tone}`} />}{label}</span>
            </div>
          ))}
      </div>

      {view === "executive" && <ExecutiveView data={data} />}
      {view === "pm" && <PmView data={data} />}
      {view === "admin" && <AdminView data={data} />}
      {view === "pmo" && <>
      <Card title={o.attention} desc={o.attentionDesc}>
        {data && !urgent.length && <div className="insight ok">{o.nothing}</div>}
        <div className="grid cols-2">
          {urgent.map((g) => (
            <div key={g.key} className="attn">
              <div className="row attn-head">
                <b>{g.title}</b><span className="badge red">{"count" in g ? g.count : g.items.length}</span>
                <a className="tap-link attn-open" href={g.href}>{o.open}</a>
              </div>
              <ul className="dlog-list">{g.items.slice(0, 4).map((it, i) => <li key={i}>{it}</li>)}</ul>
            </div>
          ))}
        </div>
      </Card>

      <Card title={o.health} desc={o.healthDesc} flush>
        <div className="table-wrap">
          <table>
            <thead><tr><th>{o.project}</th><th>{o.score}</th><th>{o.progress}</th><th>{o.spi}</th><th>{o.finish}</th></tr></thead>
            <tbody>
              {(data?.projects ?? []).map((p) => (
                <Fragment key={p.project_id}>
                  <tr className="tap-row" onClick={() => setOpen(open === p.project_id ? null : p.project_id)}>
                    <td>
                      <button className="link-btn" aria-expanded={open === p.project_id}>{p.project_id}</button>
                    </td>
                    <td><span className={`badge ${TONE[p.health.band]}`}>{p.health.score} · {o.bands[p.health.band]}</span></td>
                    <td style={{ minWidth: 120 }}>
                      <div className="bar-track"><span className="bar-fill"
                        style={{ width: `${p.percent_complete}%`, background: COLOR[p.health.band] }} /></div>
                      <span className="muted">{Math.round(p.percent_complete)}%</span>
                    </td>
                    <td>{p.spi ?? "–"}</td>
                    <td className="wrap">{p.forecast_finish ?? "–"} / {p.deadline ?? "–"}<br />
                      <span className={p.slack_days != null && p.slack_days < 0 ? "badge red" : "muted"}>{o.slack(p.slack_days)}</span></td>
                  </tr>
                  {open === p.project_id && (
                    <tr className="reason-row"><td colSpan={5}>
                      <div className="row" style={{ justifyContent: "space-between" }}>
                        <b>{o.why}</b>
                        <a className="tap-link" href={`/projects?id=${encodeURIComponent(p.project_id)}`}>{t.pj.openProject}</a>
                      </div>
                      <div className="table-wrap"><table>
                        <thead><tr><th>{o.part}</th><th>{o.value}</th><th>{o.points}</th><th>{o.weight}</th><th>{o.source}</th></tr></thead>
                        <tbody>{p.health.parts.map((pt) => (
                          <tr key={pt.key}>
                            <td>{o.parts[pt.key] ?? pt.key}</td><td className="wrap">{shown(pt.key, pt.value, t)}</td>
                            <td>{pt.points}</td><td>{Math.round(pt.weight * 100)}%</td>
                            <td className="muted wrap">{o.sources[pt.key] ?? pt.source}</td>
                          </tr>))}
                        </tbody>
                      </table></div>
                    </td></tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card title={o.method}><p className="muted" style={{ margin: 0 }}>{o.methodText}</p></Card>
      </>}
    </div>
  );
}
