// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// One decision on one panel (roadmap 14, step 3): who judged it, what it rests on and whether that
// was found, the conflict, the alternatives with their risk, what nobody checked, who decided.
// No confidence of its own (docs/PANEL-EVAL.md). GET /decisions/{id}/assessment.
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";

type Ev = { kind: string; ref: string; field?: string; by?: string; resolves: boolean | null };
type Judgment = { agent: string; role: string; verdict: string | null;
  constraints?: { constraint: string | null; verdict: string }[] };
type Alt = { agent: string; kind: string | null; summary: string | null;
  risk?: { now: number | null; if_chosen: number | null; reason: string | null; why?: string } | null };
export type Panel = {
  judgments: Judgment[]; evidence: Ev[];
  evidence_found: { found: number; missing: number; not_looked_up: number };
  conflict: { any: boolean; constraints: string[] }; alternatives: Alt[]; not_checked: string[];
  people: { who: string; role: string; chosen?: string | null; justification?: string | null }[];
};

const TONE: Record<string, string> = { VERIFIED: "green", CHALLENGE: "red" };
const FOUND: Record<string, string> = { true: "green", false: "red", null: "" };

export function AssessmentPanel({ id }: { id: string }) {
  const { lang, t } = useI18n();
  const p = t.panel, r = t.rv;
  const [got, setGot] = useState<Panel | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    setGot(null); setErr("");
    api.decisionAssessment(id).then(setGot).catch((e) => setErr(errorText(e)));
  }, [id, lang]);
  if (err) return <p className="muted">{err}</p>;
  if (!got) return null;
  const label = (c: string | null) => (c ? r.constraint[c] ?? c : "–");
  return (
    <section className="panel-assess" aria-label={p.title}>
      <p className="muted small">{p.desc}</p>
      <dl className="dlog">
        <dt>{p.judgments}</dt>
        <dd>{got.judgments.length === 0 ? <span className="muted">–</span> : (
          <ul className="dlog-list">{got.judgments.map((j, i) => (
            <li key={i}>
              <b>{j.agent}</b> <span className="muted">{r.role[j.role] ?? j.role}</span>{" "}
              {j.verdict && <span className={`badge ${TONE[j.verdict] ?? "accent"}`}>{j.verdict}</span>}
              {j.constraints && j.constraints.length > 0 && (
                <span className="muted"> · {j.constraints.map((c) => `${label(c.constraint)} ${c.verdict === "CHALLENGE" ? "✗" : "✓"}`).join(", ")}</span>
              )}
            </li>
          ))}</ul>
        )}</dd>
        <dt>{p.conflict}</dt>
        <dd>{got.conflict.any ? <>
          {p.conflictOn}{" "}
          {got.conflict.constraints.map((c) => <span key={c} className="badge red" style={{ marginRight: 6 }}>{label(c)}</span>)}
        </> : <span className="muted">{p.noConflict}</span>}</dd>
        <dt>{p.evidence}</dt>
        <dd>
          <div className="muted small">{p.found(got.evidence_found.found, got.evidence_found.missing, got.evidence_found.not_looked_up)}</div>
          {got.evidence.length > 0 && (
            <div className="rv-ev">{got.evidence.map((e, i) => (
              <span key={i} className={`chip ${FOUND[String(e.resolves)] ?? ""}`} title={p.state[String(e.resolves)]}>
                {e.by && e.by !== "decision" ? `${e.by}: ` : ""}{r.ev(e)} · {p.state[String(e.resolves)]}
              </span>
            ))}</div>
          )}
        </dd>
        <dt>{p.alternatives}</dt>
        <dd>{got.alternatives.length === 0 ? <span className="muted">{p.noAlternatives}</span> : (
          <ul className="dlog-list">{got.alternatives.map((a, i) => (
            <li key={i}>
              <span className="badge accent">{r.altKinds[a.kind ?? ""] ?? a.kind}</span> {a.summary}
              {a.risk && (
                <div className="muted">
                  {a.risk.now !== null ? r.altRisk(a.risk.now, a.risk.if_chosen) : r.altRiskNone}
                  {a.risk.reason && a.risk.why ? ` (${a.risk.why})` : ""}
                </div>
              )}
            </li>
          ))}</ul>
        )}</dd>
        {got.not_checked.length > 0 && <>
          <dt>{p.notChecked}</dt>
          <dd>{got.not_checked.map((m) => <span key={m} className="badge amber" style={{ marginRight: 6 }}>{label(m)}</span>)}</dd>
        </>}
        <dt>{p.people}</dt>
        <dd>{got.people.length === 0 ? <span className="muted">{p.noPeople}</span> : (
          <ul className="dlog-list">{got.people.map((x, i) => (
            <li key={i}><b>{x.who}</b> <span className="muted">{r.role[x.role] ?? x.role}</span>
              {x.chosen && <> · {x.chosen}</>}{x.justification && <span className="muted"> · {x.justification}</span>}</li>
          ))}</ul>
        )}</dd>
      </dl>
    </section>
  );
}
