// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// A4's chance that the work behind a risk slips, its measured 95% interval and the reasons
// (roadmap 13, step 2). The table scorer gives the kinds of tasks the alert rests on; the
// learned model gives the three features that moved its score most (docs/PREDICT-EVAL.md).
import { useI18n } from "../lib/i18n";

export type Assessment = {
  scorer: "table" | "model";
  probability: number;
  measured?: number | null;
  interval: [number, number] | null;
  tasks: number;
  reasons: { feature: string; effect?: number; value?: number; count?: number; rate?: number }[];
};

const pct = (x: number) => Math.round(x * 100);
const pct1 = (x: number) => Math.round(x * 1000) / 10;  // intervals can be narrow
// yes/no features: their mean over the tasks is a share
const BINARY = new Set(["started", "in_review", "bug", "feature", "task", "has_assignee", "has_estimate"]);

export function ChanceBadge({ a }: { a?: Assessment | null }) {
  const { t } = useI18n();
  if (!a) return null;
  return <span className="chip" title={t.rk.chance}>{pct(a.probability)}%</span>;
}

export function RiskChance({ a }: { a?: Assessment | null }) {
  const { t } = useI18n();
  const r = t.rk;
  if (!a) return null;
  const shown = (f: string, v?: number) => v == null ? "" : !BINARY.has(f) ? `${v}`
    : v === 1 ? t.common2.yes : v === 0 ? t.common2.no : r.share(pct(v));
  return (
    <div className="stack" style={{ gap: 4, marginTop: 8 }}>
      <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
        <span>{r.chance}: <b>{pct(a.probability)}%</b></span>
        <span className="muted">{a.scorer === "model"
          ? (a.measured != null && a.interval ? r.measured(pct(a.measured), pct1(a.interval[0]), pct1(a.interval[1])) : r.noInterval)
          : (a.interval ? r.interval(pct1(a.interval[0]), pct1(a.interval[1])) : r.noInterval)}</span>
        <span className="muted">{r.tasks(a.tasks)} · {a.scorer === "model" ? r.model : r.table}</span>
      </div>
      {a.reasons.length > 0 && (
        <ul className="muted wrap" style={{ margin: 0, paddingLeft: 18 }} aria-label={r.reasons}>
          {a.reasons.map((x) => (
            <li key={x.feature}>
              {r.f[x.feature] ?? x.feature}
              {a.scorer === "model"
                ? <>: {shown(x.feature, x.value)} ({r.effect(Math.round((x.effect ?? 0) * 100))})</>
                : <>: {r.kindRate(x.count ?? 0, pct(x.rate ?? 0))}</>}
            </li>))}
        </ul>)}
    </div>
  );
}
