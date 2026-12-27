// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Earned value in hours (roadmap 13, step 4; agents/evm.py, cost): CPI, EAC, VAC and TCPI from
// the hours logged in the tracker. Not computed, with the reason, when started tasks have no
// logged hours.
import { useI18n } from "../lib/i18n";
import { Card } from "./shell";

export type Cost = {
  computed: boolean; reason?: string; missing?: string[]; bac: number; ev: number; ac: number;
  tasks_logged: number; tasks: number; cpi?: number; eac?: number | null; eac_as_planned?: number;
  vac?: number | null; tcpi?: number | null;
};

export function CostCard({ c }: { c?: Cost | null }) {
  const { t } = useI18n();
  const s = t.cs;
  if (!c) return null;
  const row = (label: string, value: React.ReactNode) => <li><span>{label}</span><b>{value}</b></li>;
  return (
    <Card title={s.title} desc={s.desc}>
      <ul className="ms-list">
        {row(s.bac, s.h(c.bac))}
        {row(s.ev, s.h(c.ev))}
        {row(s.ac, s.h(c.ac))}
        {c.computed && <>
          {row(s.cpi, <span className={`badge ${(c.cpi ?? 0) < 0.9 ? "red" : (c.cpi ?? 0) < 1 ? "amber" : "green"}`}>{c.cpi}</span>)}
          {c.eac != null && row(s.eac, <>{s.h(c.eac)} {c.vac != null && <span className={`badge ${c.vac < 0 ? "red" : "green"}`}>{c.vac < 0 ? s.over : s.under} {s.h(Math.abs(c.vac))}</span>}</>)}
          {c.eac_as_planned != null && row(s.eacPlan, s.h(c.eac_as_planned))}
          {c.tcpi != null && row(s.tcpi, c.tcpi)}
        </>}
      </ul>
      <p className="muted wrap" style={{ margin: "8px 0 0" }}>
        {c.computed ? s.logged(c.tasks_logged, c.tasks)
          : c.reason === "started_without_actuals" ? s.missing(c.missing ?? []) : s.noActuals}
      </p>
    </Card>
  );
}
