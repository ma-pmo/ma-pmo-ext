// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// A case (GET /cases, core/cases.py) in plain words.
import type { Messages } from "./messages";
import type { Ask, Lead } from "./screens";

export type Question = {
  approval_id: number; kind: string; subject: string; title: string; repeats: number; needs_reason: boolean;
  two_people: boolean; paused_run: string | null; decision_id: string | null; accountable: string[]; signoffs: { who: string }[];
  payload: { schema: string; data: any }; review: any; task_ref: string;
  exception: { breaches: { project: string; dimension: string; forecast: number; tolerance: number }[] } | null;
};
export type Voice = { agent: string; decision?: string; conditions?: string[]; severity?: string;
  probability?: number | null; rationale?: string; constraint?: string };
export type Finding = { agent: string | null; kind: string; [k: string]: any };
export type Case = {
  project_id: string | null; waiting: number; questions: Question[]; needs_reason: boolean; project: any;
  split: { gate: string; for: Voice[]; against: Voice[] } | null; findings: Finding[];
};
export type Cases = { scope: string; waiting: number; cases: Case[];
  clear: { project_id: string; slack_days: number | null }[] };

export const caseHref = (c: { project_id: string | null }) =>
  `/case${c.project_id ? `?project=${encodeURIComponent(c.project_id)}` : ""}`;

export const agentName = (t: Messages, id: string | null) => id ? t.sc.agent[id] ?? id : t.sc.tracker;
// agents name each other by id in what they write: show what they do instead
export const inWords = (t: Messages, text: string) => text.replace(/\bA[1-8]\b/g, (id) => t.sc.agent[id]);
export const gateName = (t: Messages, gate: string) => t.sc.gate[gate] ?? gate;

export function caseTitle(t: Messages, c: Case): string {
  const k = t.sc.case;
  const schedule = c.findings.find((f) => f.kind === "schedule");
  const waits = schedule?.waiting_tasks?.[0]?.task_id;
  const risky = c.findings.some((f) => f.kind === "risk" && ["high", "critical"].includes(f.severity));
  const [lead, x]: [Lead, any] = schedule?.slack_days < 0 ? ["late", -schedule!.slack_days]
    : waits ? ["blocked", waits] : risky ? ["risk", null] : ["none", null];
  const gate = c.questions.find((q) => q.kind === "gate" && q.payload.data.gate === c.split?.gate)
    ?? c.questions.find((q) => q.kind === "gate");
  // someone approved and a second person has to: that is what is left, not the question itself
  const signed = c.questions.length > 0 && c.questions.every((q) => q.signoffs.length > 0);
  const ask: Ask = signed ? "second" : gate ? "gate" : c.questions.some((q) => q.kind === "schedule") ? "schedule"
    : c.questions.some((q) => q.kind === "risk") ? "risk" : "other";
  return `${k.lead[lead](x)} ${k.ask[ask](gate ? gateName(t, gate.payload.data.gate) : null)}`.trim().replace(/([。？]) /g, "$1");
}

export function splitLine(t: Messages, c: Case): string {
  if (!c.split) return t.sc.case.noSplit;
  const names = (v: Voice[]) => v.map((x) => agentName(t, x.agent)).join(t.common2.comma);
  return t.sc.case.line(names(c.split.for), names(c.split.against));
}

export function findingText(t: Messages, f: Finding): string {
  const w = t.sc.case.f;
  if (f.kind === "schedule") {
    const waits = (f.waiting_tasks ?? []).slice(0, 2).map((x: any) => w.waits(x.task_id, x.for.join(t.common2.comma))).join("");
    return w.schedule(f) + waits;
  }
  if (f.kind === "risk") return w.risk(f, t.ov.sev[f.severity] ?? f.severity);
  return (w as any)[f.kind]?.(f) ?? "";
}

export function questionText(t: Messages, q: Question): string {
  const w = t.sc.case.q, d = q.payload.data ?? {};
  if (q.exception) {
    return w.exception(q.exception.breaches.map((b) =>
      w.breach(t.appr.dims[b.dimension] ?? b.dimension, b.forecast, b.tolerance)).join("; "));
  }
  if (q.kind === "gate") return w.gate(gateName(t, d.gate), t.pj.decision[d.decision] ?? d.decision);
  if (q.kind === "risk") return w.risk(t.ov.sev[d.severity] ?? d.severity);
  if (q.kind === "schedule") return w.schedule;
  if (q.kind === "allocation") return w.allocation;
  if (q.kind === "report") return w.report;
  return w.other(q.title);
}
