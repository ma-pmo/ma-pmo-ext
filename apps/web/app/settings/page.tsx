// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Settings: one line per part with what it is set to now, each opening its own page. A part the
// caller may not read shows no state, and its page says why.
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { useI18n } from "../lib/i18n";

const ROWS = ["policy", "guardrails", "roles", "org", "costs", "integrations", "workflows", "evaluation"] as const;

export default function SettingsPage() {
  const { lang, t } = useI18n();
  const w = t.sc.settings;
  const [now, setNow] = useState<Record<string, string>>({});
  const [version, setVersion] = useState("");
  useEffect(() => {
    const n = w.now;
    const read = (key: string, from: Promise<any>, say: (got: any) => string) =>
      from.then((got) => setNow((s) => ({ ...s, [key]: say(got) }))).catch(() => {});
    const mode = (p: any, m: string) => p.guardrails.filter((g: any) => g.mode === m).length;
    read("policy", api.policy(), (p) => n.policy(p.version, mode(p, "enforce"), mode(p, "observe")));
    read("guardrails", api.guardrailLog({ limit: 200 }), (g) => n.guardrails(g.filter((x: any) => x.decision !== "allow").length, g.length));
    read("roles", api.roles(), (r) => n.roles(r.length));
    read("org", api.orgWorkspaces(), (r) => n.org(r.length));
    read("costs", api.budgets(), (b) => n.costs((b.month.spent_usd ?? 0).toFixed(2), b.month.limit_usd ? String(b.month.limit_usd) : null));
    read("integrations", api.integrations(), (r) => n.integrations(r.filter((i: any) => i.active).length, r.length));
    read("workflows", api.workflows(), (r) => n.workflows(r.workflows.length));
    setNow((s) => ({ ...s, evaluation: n.evaluation }));
    api.system().then((s: any) => setVersion(s.version)).catch(() => {});
  }, [lang]);  // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div>
      <h1 className="big">{w.title}</h1>
      <p className="lede">{w.desc}</p>
      <nav aria-label={w.title}>
        {ROWS.map((r) => (
          <a key={r} className="set-row" href={`/${r}`}>
            <span><b>{w.row[r][0]}</b><span className="muted">{w.row[r][1]}</span></span>
            <span className="now">{now[r] ?? ""}</span>
            <span aria-hidden="true">→</span>
          </a>))}
      </nav>
      {version && <p className="muted" style={{ marginTop: 16 }}>{w.version(version)}</p>}
    </div>
  );
}
