// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
import { authConfig, idToken, refresh } from "./oidc";

// FastAPI backend client. Every request carries the UI language (?lang=en|ko|zh|ja) and, once one
// is picked, the workspace (X-Workspace).
// The address and key can be set when the container runs (app/runtime-config.js), else the
// values inlined at build time are used.
type RuntimeConfig = { apiBase?: string; apiKey?: string; sourceUrl?: string };
const runtime = (): RuntimeConfig =>
  (typeof window !== "undefined" && (window as unknown as { __MA_PMO__?: RuntimeConfig }).__MA_PMO__) || {};
const base = () => runtime().apiBase || process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";
// Only when the API runs with MA_PMO_AUTH_MODE=api_key. The key is visible to anyone who can
// open the dashboard, so use a viewer/approver key and keep the dashboard on a private network.
const apiKey = () => runtime().apiKey || process.env.NEXT_PUBLIC_API_KEY || "";

let LANG = "en";
export function setApiLang(lang: string) {
  LANG = lang;
}
let WORKSPACE = "";
export function setApiWorkspace(workspace: string) {
  WORKSPACE = workspace;
}
const scoped = (path: string, scope?: string) =>
  scope ? `${path}${path.includes("?") ? "&" : "?"}scope=${encodeURIComponent(scope)}` : path;

export const apiBase = base;
// where people using this installation get its source: yours, when you run a modified version
export const sourceUrl = () => runtime().sourceUrl || "https://github.com/ma-pmo/ma-pmo-ext";

async function raw(path: string, init?: RequestInit, retried = false): Promise<Response> {
  const sep = path.includes("?") ? "&" : "?";
  const headers = new Headers(init?.headers);
  const key = apiKey();
  // an ID token only when the API signs people in with OIDC (a leftover one is not sent)
  const token = typeof window !== "undefined" && (await authConfig(base())).mode === "oidc" ? idToken() : "";
  if (token) headers.set("Authorization", `Bearer ${token}`);
  else if (key) headers.set("X-API-Key", key);
  if (WORKSPACE && !headers.has("X-Workspace")) headers.set("X-Workspace", WORKSPACE);
  const res = await fetch(`${base()}${path}${sep}lang=${LANG}`, { cache: "no-store", ...init, headers });
  // signed in with OIDC and the ID token ran out: refresh once and send again
  if (res.status === 401 && !retried && typeof window !== "undefined") {
    const cfg = await authConfig(base());
    if (cfg.mode === "oidc" && (await refresh(cfg).catch(() => false))) return raw(path, init, true);
  }
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res;
}
const req = async (path: string, init?: RequestInit) => (await raw(path, init)).json();

// the validator's list from a 422 ({"detail": {"problems": [...]}}), else the error itself
// The text of a failed request, for an error message on the page.
export function errorText(err: unknown): string {
  return String((err as Error)?.message || err);
}

export function problemsOf(err: unknown): string[] {
  const text = String((err as Error)?.message ?? err);
  try {
    const body = JSON.parse(text.slice(text.indexOf("{")));
    if (Array.isArray(body?.detail?.problems)) return body.detail.problems;
    if (typeof body?.detail === "string") return [body.detail];
  } catch {
    // not JSON
  }
  return [text];
}

const json = (body: unknown): RequestInit => ({
  method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
});

const STOP_CHANGED = "ma-pmo-stop";
export function onStopChange(f: (stopped: boolean) => void): () => void {
  const heard = (e: Event) => f((e as CustomEvent<boolean>).detail);
  window.addEventListener(STOP_CHANGED, heard);
  return () => window.removeEventListener(STOP_CHANGED, heard);
}

export const api = {
  portfolio: (id: string) => req(`/portfolio/${encodeURIComponent(id)}`),
  overview: (scope?: string) => req(scoped(`/overview`, scope)),
  raid: (scope?: string, status?: string) => req(scoped(`/raid${status ? `?status=${status}` : ""}`, scope)),
  addRaid: (body: unknown) => req(`/raid`, json(body)),
  raidAction: (key: string, body: unknown, scope?: string) =>
    req(scoped(`/raid/${encodeURIComponent(key)}/actions`, scope), json(body)),
  closeRaid: (key: string, body: unknown, scope?: string) =>
    req(scoped(`/raid/${encodeURIComponent(key)}/close`, scope), json(body)),
  projects: (scope?: string) => req(scoped(`/projects`, scope)),
  project: (id: string, scope?: string) => req(scoped(`/projects/${encodeURIComponent(id)}`, scope)),
  whatIf: (id: string, task: string, days: number, scope?: string) =>
    req(scoped(`/projects/${encodeURIComponent(id)}/what-if?task=${encodeURIComponent(task)}&days=${days}`, scope)),
  projectSprint: (id: string) => req(`/projects/${encodeURIComponent(id)}/sprint`),
  kpi: (axis?: string) => req(`/kpi${axis ? `?axis=${axis}` : ""}`),
  risks: (scope?: string) => req(scoped(`/risks`, scope)),
  resourceLoad: (scope?: string) => req(scoped(`/resources/load`, scope)),
  allocations: (scope?: string) => req(scoped(`/allocations`, scope)),
  messages: (limit = 15) => req(`/messages?limit=${limit}`),
  plan: (scope?: string) => req(scoped(`/plan`, scope), { method: "POST" }),
  allocate: (scope?: string) => req(scoped(`/allocate`, scope), { method: "POST" }),
  scenarios: () => req(`/scenarios`),
  workflows: () => req(`/workflows`),
  workflow: (id: string) => req(`/workflows/${encodeURIComponent(id)}`),
  runs: (q: { workflow?: string; status?: string; limit?: number } = {}) => {
    const params = new URLSearchParams(Object.entries(q).filter(([, v]) => v != null).map(([k, v]) => [k, String(v)]));
    const query = params.toString();
    return req(`/runs${query ? `?${query}` : ""}`);
  },
  runWorkflow: (runId: string) => req(`/runs/${encodeURIComponent(runId)}/workflow`),
  runBoard: (runId: string) => req(`/runs/${encodeURIComponent(runId)}/board`),
  workflowVersions: (id: string) => req(`/workflows/${encodeURIComponent(id)}/versions`),
  workflowVersion: (id: string, version: number) =>
    req(`/workflows/${encodeURIComponent(id)}/versions/${version}`),
  agents: () => req(`/agents`),
  costs: (by: string, days?: number) => req(`/costs?by=${by}${days ? `&days=${days}` : ""}`),
  budgets: () => req(`/budgets`),
  recommendations: () => req(`/recommendations`),
  replay: (workflow_id: string, step_id: string, repeat: number) =>
    req(`/recommendations/replay`, json({ workflow_id, step_id, repeat })),
  decide: (id: number, action: "approve" | "reject") =>
    req(`/recommendations/${id}/${action}`, { method: "POST" }),
  setBudget: (kind: string, warn_usd: number | null, limit_usd: number | null) =>
    req(`/budgets/${kind}`, { method: "PUT", headers: { "content-type": "application/json" },
      body: JSON.stringify({ warn_usd, limit_usd }) }),
  validateWorkflow: (spec: unknown) => req(`/workflows/validate`, json({ spec })),
  dryRun: (spec: unknown) => req(`/workflows/dry-run`, json({ spec })),
  saveDraft: (id: string, spec: unknown, note: string) =>
    req(`/workflows/${encodeURIComponent(id)}/versions`, json({ spec, note })),
  publishVersion: (id: string, version: number) =>
    req(`/workflows/${encodeURIComponent(id)}/versions/${version}/publish`, { method: "POST" }),
  runScenario: (id: string) =>
    req(`/scenarios/${id}/run?format=markdown`, { method: "POST" }),
  gateReview: (gate = "G2-planning", scope?: string) =>
    req(scoped(`/gate-review?gate=${encodeURIComponent(gate)}`, scope), { method: "POST" }),
  knowledgeSearch: (q: string) => req(`/knowledge/search?q=${encodeURIComponent(q)}`),
  approvals: () => req(`/approvals`),
  cases: (scope?: string) => req(scoped(`/cases`, scope)),
  // answer one question of a case; the earlier requests that asked the same go with it
  answerCase: (id: number, body: { approver: string; decision: "approve" | "reject"; rationale?: string;
    conditions?: { text: string; due?: string; debtor?: string }[] }) =>
    req(`/approvals/${id}`, json({ ...body, close_repeats: true })),
  messagesFrom: (sender: string, limit = 30) => req(`/messages?sender=${encodeURIComponent(sender)}&limit=${limit}`),
  resolveApproval: (id: number, approver: string, decision: "approve" | "reject",
    rationale?: string) =>
    req(`/approvals/${id}`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ approver, decision, rationale }),
    }),
  orchestrate: (goal: string, task_ref = "PORTFOLIO#2026-Q1") =>
    req(`/orchestrate`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ goal, task_ref }),
    }),
  health: () => req(`/health`),
  evaluation: () => req(`/eval`),
  retrieval: () => req(`/eval/retrieval`),
  system: () => req(`/system`),
  whoami: () => req(`/auth/whoami`),
  workspaces: () => req(`/workspaces`),
  portfolios: () => req(`/portfolios`),
  validateTemplate: (zip: Blob) =>
    req(`/templates/validate`, {
      method: "POST",
      headers: { "content-type": "application/zip" },
      body: zip,
    }),
  integrations: () => req(`/integrations`),
  reports: (kind?: string) => req(`/reports${kind ? `?kind=${encodeURIComponent(kind)}` : ""}`),
  report: (id: string) => req(`/reports/${encodeURIComponent(id)}`),
  // the rendered report, fetched with the workspace and key headers a plain link would not send
  reportExport: async (id: string, format: string) =>
    raw(`/reports/${encodeURIComponent(id)}/export?format=${format}`),
  // policy, guardrails, tolerances, stop switch, evidence (roadmap 10)
  policy: () => req(`/policy`),
  policyVersions: () => req(`/policy/versions`),
  changePolicy: (guardrails: Record<string, { mode?: string; params?: unknown }>, note = "") =>
    req(`/policy`, { method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify({ guardrails, note }) }),
  setTolerances: (tolerances: Record<string, unknown>, note = "") =>
    req(`/tolerances`, { method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify({ tolerances, note }) }),
  guardrailLog: (f: { name?: string; point?: string; outcome?: string; decision?: string; run?: string; limit?: number } = {}) => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v).map(([k, v]) => [k, String(v)]));
    return req(`/guardrails${q.size ? `?${q}` : ""}`);
  },
  stop: () => req(`/stop`),
  setStop: (body: { all: boolean; agents?: string[]; notifiers?: string[]; note?: string }) =>
    req(`/stop`, { method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }).then((s) => {
      window.dispatchEvent(new CustomEvent(STOP_CHANGED, { detail: !!s.all }));  // every stop button on the page follows
      return s;
    }),
  evidence: (format: "md" | "json", since?: string, until?: string) => {
    const q = new URLSearchParams(Object.entries({ format, since, until }).filter(([, v]) => v) as [string, string][]);
    return raw(`/evidence?${q}`);
  },
  // commitments, questions and roles (roadmap 9)
  commitments: (f: { state?: string; debtor?: string; project?: string; decision?: string } = {}) => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v).map(([k, v]) => [k, String(v)]));
    return req(`/commitments${q.size ? `?${q}` : ""}`);
  },
  commitmentOp: (id: string, op: string, body: { by: string; note?: string; to?: string; reference?: string }) =>
    req(`/commitments/${encodeURIComponent(id)}/${op}`, {
      method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
    }),
  questions: () => req(`/questions`),
  answerQuestion: (id: string, by: string, value: unknown) =>
    req(`/questions/${encodeURIComponent(id)}/answer`, {
      method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ by, value }),
    }),
  // the organisation's admin view (roadmap 18)
  orgAccess: () => req(`/org`),
  orgWorkspaces: () => req(`/org/workspaces`),
  orgUsage: (months = 6) => req(`/org/usage?months=${months}`),
  orgUsageCsv: async (months = 6) => (await raw(`/org/usage?months=${months}&format=csv`)).text(),
  // retention of audit records in one workspace (roadmap 18), not necessarily the picked one
  retention: (ws: string) => req(`/retention`, { headers: { "X-Workspace": ws } }),
  setRetention: (ws: string, periods: Record<string, number | null>, note = "") =>
    req(`/retention`, { method: "PUT", headers: { "content-type": "application/json", "X-Workspace": ws },
      body: JSON.stringify({ periods, note }) }),
  applyRetention: (ws: string, dryRun: boolean) =>
    req(`/retention/apply?dry_run=${dryRun}`, { method: "POST", headers: { "X-Workspace": ws } }),
  createWorkspace: (body: { id: string; name: string }) => req(`/org/workspaces`, json(body)),
  orgMembers: (id: string) => req(`/org/workspaces/${encodeURIComponent(id)}/members`),
  grantMember: (id: string, body: { principal: string; role: string }) =>
    req(`/org/workspaces/${encodeURIComponent(id)}/members`, json(body)),
  revokeMember: (id: string, member: string, role: string) =>
    req(`/org/workspaces/${encodeURIComponent(id)}/members?member=${encodeURIComponent(member)}&role=${encodeURIComponent(role)}`, { method: "DELETE" }),
  roles: () => req(`/roles`),
  assignRole: (body: { kind: string; role: string; person: string; project?: string }) =>
    req(`/roles`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }),
  removeRole: (id: number) => req(`/roles/${id}`, { method: "DELETE" }),
  // decision log, communication log and threads (roadmap 8)
  decisions: (f: { kind?: string; status?: string; subject?: string; limit?: number } = {}) => {
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v !== undefined && v !== "")
      .map(([k, v]) => [k, String(v)]));
    return req(`/decisions${q.size ? `?${q}` : ""}`);
  },
  decision: (id: string) => req(`/decisions/${encodeURIComponent(id)}`),
  decisionAssessment: (id: string) => req(`/decisions/${encodeURIComponent(id)}/assessment`),
  decisionProvenance: (id: string) => raw(`/decisions/${encodeURIComponent(id)}/provenance`),
  communications: (run: string) => req(`/communications?run=${encodeURIComponent(run)}&limit=200`),
  conversation: (run: string) => req(`/messages?conversation=${encodeURIComponent(run)}&limit=200`),
  testIntegration: (name: string) =>
    req(`/integrations/${encodeURIComponent(name)}/test`, { method: "POST" }),
};

// direct links (downloads, reports opened in a new tab)
export const links = {
  reportHtml: () => `${base()}/eval/report?format=html&lang=${encodeURIComponent(LANG)}`,
  reportMd: () => `${base()}/eval/report?format=md&lang=${encodeURIComponent(LANG)}`,
  dataTemplate: (empty = false) => `${base()}/templates/data.zip${empty ? "?empty=true" : ""}`,
};
