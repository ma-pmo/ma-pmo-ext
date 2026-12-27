// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// The active sprint's forecast (roadmap 13, step 3, docs/SPRINT-EVAL.md): the expected done
// count with the interval measured on test sprints, and each open task's chance of being done
// when the sprint closes, with the three features that moved its score most. GET
// /projects/{id}/sprint; shows nothing when no model file is set or the tracker has no sprint.
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { Card } from "./shell";

type Reason = { feature: string; effect: number; value: number };
type Task = { task_id: string; probability: number; measured: { rate: number; ci95: [number, number] } | null; reasons: Reason[] };
type Forecast = {
  available: boolean; sprint?: { id: string; name?: string; start?: string; end?: string };
  elapsed_share: number; total: number; done: number; open: number; expected_done: number;
  interval: [number, number] | null; interval_from: { at: number } | null; tasks: Task[];
};

const pct = (x: number) => Math.round(x * 100);
const pct1 = (x: number) => Math.round(x * 1000) / 10;  // measured intervals can be narrow
const one = (x: number) => x.toFixed(1);
const BINARY = new Set(["started", "in_review", "bug", "feature", "task", "has_assignee", "has_points"]);
const SHARES = new Set(["elapsed_share", "sprint_done_share", "sprint_started_share", "board_prior_completion_rate"]);

export function SprintForecast({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const s = t.sp;
  const [f, setF] = useState<Forecast | null>(null);
  useEffect(() => {
    let live = true;
    api.projectSprint(id).then((got: Forecast) => { if (live) setF(got); }).catch(() => { if (live) setF(null); });
    return () => { live = false; };
  }, [id, lang]);
  if (!f?.available) return null;
  const shown = (k: string, v: number) => BINARY.has(k) ? (v === 1 ? t.common2.yes : t.common2.no)
    : SHARES.has(k) && v >= 0 ? `${pct(v)}%` : `${v}`;
  return (
    <Card title={`${s.title}${f.sprint?.name ? ` · ${f.sprint.name}` : ""}`} desc={s.desc} flush>
      <div className="row" style={{ gap: 14, flexWrap: "wrap", padding: "12px 16px" }}>
        <b>{s.expected(one(f.expected_done), f.total)}</b>
        <span className="muted">{f.interval && f.interval_from
          ? s.interval(one(f.interval[0]), one(f.interval[1]), pct(f.interval_from.at)) : s.noInterval}</span>
        <span className="muted">{s.progress(f.done, f.open, pct(f.elapsed_share))}</span>
      </div>
      <div className="table-wrap"><table>
        <thead><tr><th>{s.task}</th><th>{s.chance}</th><th>{s.measured}</th><th>{s.why}</th></tr></thead>
        <tbody>{f.tasks.map((x) => (
          <tr key={x.task_id}>
            <td><b>{x.task_id}</b></td>
            <td><span className={`badge ${x.probability < 0.3 ? "red" : x.probability < 0.6 ? "amber" : "green"}`}>{pct(x.probability)}%</span></td>
            <td className="muted">{x.measured ? s.measuredRate(pct(x.measured.rate), pct1(x.measured.ci95[0]), pct1(x.measured.ci95[1])) : "–"}</td>
            <td className="wrap muted">{x.reasons.map((r) => `${s.f[r.feature] ?? r.feature}: ${shown(r.feature, r.value)} (${s.effect(Math.round(r.effect * 100))})`).join(" · ")}</td>
          </tr>))}
        </tbody>
      </table></div>
    </Card>
  );
}
