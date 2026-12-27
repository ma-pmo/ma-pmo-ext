// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// The organisation's admin view (roadmap 18 step 2): every workspace with its members, budget,
// policy version and stop switch; members granted and revoked here; where roles come from.
// GET/POST /org/workspaces, GET/POST/DELETE /org/workspaces/{id}/members, GET /org.
import { useEffect, useState } from "react";
import { api, errorText } from "../lib/api";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { Card, PageHeader, ErrorCard } from "../components/shell";
import { Icon } from "../components/icons";
import { RetentionCard, UsageCard } from "./parts";

type Ws = {
  id: string; name: string; members: number; admins: string[]; stopped: boolean;
  budget: { spent_usd: number; warn_usd: number | null; limit_usd: number | null };
  policy: { version: number; created_by: string | null; created_at: string | null };
};
type Member = { principal: string; roles: string[] };
type Mapping = { roles: string[]; workspaces: Record<string, string[]> };
type Access = {
  mode: string; roles: string[];
  oidc?: { issuer: string; client_id: string; groups_claim: string; subject_claim: string; groups: (Mapping & { group: string })[] };
  api_keys?: (Mapping & { name: string })[];
};
const ROLES = ["viewer", "operator", "approver", "admin"];

const grants = (m: Mapping) =>
  [...m.roles.map((r) => r), ...Object.entries(m.workspaces).flatMap(([w, rs]) => rs.map((r) => `${w}/${r}`))];

export default function Org() {
  const { lang, t } = useI18n();
  const o = t.orgp;
  const place = usePlace();
  const [rows, setRows] = useState<Ws[] | null>(null);
  const [orgErr, setOrgErr] = useState("");
  const [access, setAccess] = useState<Access | null>(null);
  const [picked, setPicked] = useState("");
  const [members, setMembers] = useState<Member[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [newWs, setNewWs] = useState({ id: "", name: "" });
  const [grant, setGrant] = useState({ principal: "", role: "viewer" });
  const ws = picked || place.workspace;

  const load = async () => {
    try { setRows(await api.orgWorkspaces()); setOrgErr(""); } catch (e) { setRows(null); setOrgErr(errorText(e)); }
    api.orgAccess().then(setAccess).catch(() => setAccess(null));
  };
  const loadMembers = async (id: string) => {
    if (!id) return;
    try { setMembers((await api.orgMembers(id)).members); setErr(""); } catch (e) { setMembers(null); setErr(errorText(e)); }
  };
  useEffect(() => { load(); }, [lang]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { loadMembers(ws); }, [ws, lang]);  // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (f: () => Promise<unknown>) => {
    setBusy(true); setErr("");
    try { await f(); await Promise.all([load(), loadMembers(ws)]); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  };
  const money = (v: number | null) => (v == null ? "–" : `$${v.toFixed(2)}`);
  const open = (id: string, href: string) => { place.setWorkspace(id); window.location.assign(href); };

  return (
    <div className="stack">
      <PageHeader title={t.nav.org} desc={t.pages.org}
        actions={<button className="ghost" onClick={() => { load(); loadMembers(ws); }}><Icon.refresh />{t.common2.refresh}</button>} />
      {err && <ErrorCard label={t.common.error}>{err}</ErrorCard>}

      <Card title={o.workspaces} desc={orgErr ? o.orgOnly : o.workspacesDesc} flush>
        {rows === null ? <div className="empty">{orgErr ? o.orgOnly : t.common2.loading}</div> : (
          <div className="table-wrap">
            <table className="org-table">
              <thead>
                <tr><th>{o.workspace}</th><th className="num">{o.members}</th><th>{o.admins}</th>
                  <th className="num">{o.spent}</th><th className="num">{o.limit}</th><th>{o.policy}</th><th>{o.state}</th><th /></tr>
              </thead>
              <tbody>
                {rows.map((w) => (
                  <tr key={w.id} className={w.id === ws ? "selected" : undefined}>
                    <td><b>{w.name}</b> <span className="muted">{w.id}</span></td>
                    <td className="num">{w.members}</td>
                    <td>{w.admins.length ? w.admins.join(", ") : <span className="muted">{o.noAdmins}</span>}</td>
                    <td className="num">{money(w.budget.spent_usd)}</td>
                    <td className="num">{money(w.budget.limit_usd)}</td>
                    <td>{w.policy.version ? `v${w.policy.version}` : <span className="muted">{o.defaults}</span>}</td>
                    <td>{w.stopped ? <span className="badge red">{t.shellStop.on}</span> : <span className="badge green">{o.running}</span>}</td>
                    <td><div className="row" style={{ gap: 6, justifyContent: "flex-end", flexWrap: "nowrap" }}>
                      <button className="sm ghost" onClick={() => setPicked(w.id)} aria-pressed={w.id === ws}>{o.showMembers}</button>
                      <button className="sm ghost" onClick={() => open(w.id, "/costs")}>{o.budget}</button>
                      <button className="sm ghost" onClick={() => open(w.id, "/policy")}>{o.policyLink}</button>
                    </div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {rows !== null && (
          <form className="row card-foot" style={{ gap: 8, flexWrap: "wrap" }} onSubmit={(e) => {
            e.preventDefault();
            run(() => api.createWorkspace({ id: newWs.id.trim(), name: newWs.name.trim() }));
            setNewWs({ id: "", name: "" });
          }}>
            <label className="row" style={{ gap: 6 }}><span className="muted">{o.id}</span>
              <input className="input" value={newWs.id} placeholder="acme" onChange={(e) => setNewWs({ ...newWs, id: e.target.value })} />
            </label>
            <label className="row" style={{ gap: 6 }}><span className="muted">{o.name}</span>
              <input className="input" value={newWs.name} placeholder="Acme" onChange={(e) => setNewWs({ ...newWs, name: e.target.value })} />
            </label>
            <button disabled={busy || !newWs.id.trim()}>{o.create}</button>
          </form>
        )}
      </Card>

      <Card title={o.membersOf(ws)} desc={o.membersDesc} flush>
        {members === null ? <div className="empty">{o.notAdminHere}</div> : (
          <>
            {members.length === 0 ? <div className="empty">{o.noMembers}</div> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>{o.person}</th><th>{o.roles}</th></tr></thead>
                  <tbody>
                    {members.map((m) => (
                      <tr key={m.principal}>
                        <td>{m.principal}</td>
                        <td>{m.roles.map((r) => (
                          <span key={r} className="badge" style={{ marginRight: 4 }}>
                            {r}
                            <button className="ghost sm remove-x" aria-label={`${o.revoke} ${m.principal} ${r}`} disabled={busy}
                              onClick={() => run(() => api.revokeMember(ws, m.principal, r))}>×</button>
                          </span>
                        ))}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <form className="row card-foot" style={{ gap: 8, flexWrap: "wrap" }} onSubmit={(e) => {
              e.preventDefault();
              run(() => api.grantMember(ws, { principal: grant.principal.trim(), role: grant.role }));
              setGrant((g) => ({ ...g, principal: "" }));
            }}>
              <label className="row" style={{ gap: 6 }}><span className="muted">{o.person}</span>
                <input className="input" value={grant.principal} placeholder="ana@example.com"
                  onChange={(e) => setGrant({ ...grant, principal: e.target.value })} />
              </label>
              <label className="row" style={{ gap: 6 }}><span className="muted">{o.role}</span>
                <select className="input" value={grant.role} onChange={(e) => setGrant({ ...grant, role: e.target.value })}>
                  {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </label>
              <button disabled={busy || !grant.principal.trim()}>{o.grant}</button>
            </form>
          </>
        )}
      </Card>

      {members !== null && <RetentionCard ws={ws} />}
      {rows !== null && <UsageCard />}

      {access && (
        <Card title={o.access} desc={o.modes[access.mode] ?? access.mode} flush>
          {access.oidc && (
            <>
              <div className="card-body muted">{o.issuer}: <code>{access.oidc.issuer}</code> · {o.client}: <code>{access.oidc.client_id}</code> · {o.claims(access.oidc.groups_claim, access.oidc.subject_claim)}</div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>{o.group}</th><th>{o.gives}</th></tr></thead>
                  <tbody>{access.oidc.groups.map((g) => (
                    <tr key={g.group}><td><code>{g.group}</code></td><td>{grants(g).map((x) => <span key={x} className="badge" style={{ marginRight: 4 }}>{x}</span>)}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            </>
          )}
          {access.api_keys && (
            <div className="table-wrap">
              <table>
                <thead><tr><th>{o.keyName}</th><th>{o.gives}</th></tr></thead>
                <tbody>{access.api_keys.map((k) => (
                  <tr key={k.name}><td>{k.name}</td><td>{grants(k).map((x) => <span key={x} className="badge" style={{ marginRight: 4 }}>{x}</span>)}</td></tr>
                ))}</tbody>
              </table>
            </div>
          )}
          <div className="card-body muted">{o.plusMembers}</div>
        </Card>
      )}
    </div>
  );
}
