// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Admin app shell: grouped sidebar navigation, top bar with API status and language switch.
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactElement, type ReactNode } from "react";
import { api, apiBase, sourceUrl } from "../lib/api";
import { authConfig, forget, idToken, refresh, signIn, signedIn, signOut, type AuthConfig } from "../lib/oidc";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import type { Lang } from "../lib/messages";
import { Icon } from "./icons";

const LANGS: { code: Lang; label: string }[] = [
  { code: "en", label: "EN" },
  { code: "ko", label: "한국어" },
];

type Item = { href: string; key: "overview" | "projects" | "raid" | "resources" | "dashboard" | "scenarios" | "workflows" | "approvals" | "inbox" | "decisions" | "reports" | "evaluation" | "costs" | "integrations" | "org" | "roles" | "policy" | "guardrails"; icon: () => ReactElement };
// what a PMO works with first; then analysis; agent and platform settings last (UI/UX phase 1)
const GROUPS: { key: "work" | "insights" | "admin"; items: Item[] }[] = [
  {
    key: "work",
    items: [
      { href: "/", key: "overview", icon: Icon.dashboard },
      { href: "/projects", key: "projects", icon: Icon.projects },
      { href: "/raid", key: "raid", icon: Icon.raid },
      { href: "/resources", key: "resources", icon: Icon.resources },
      { href: "/approvals", key: "approvals", icon: Icon.approvals },
      { href: "/inbox", key: "inbox", icon: Icon.inbox },
      { href: "/decisions", key: "decisions", icon: Icon.decisions },
      { href: "/reports", key: "reports", icon: Icon.reports },
    ],
  },
  {
    key: "insights",
    items: [
      { href: "/kpi", key: "dashboard", icon: Icon.kpi },
      { href: "/evaluation", key: "evaluation", icon: Icon.evaluation },
    ],
  },
  { key: "admin", items: [
    { href: "/scenarios", key: "scenarios", icon: Icon.scenarios },
    { href: "/workflows", key: "workflows", icon: Icon.workflows },
    { href: "/costs", key: "costs", icon: Icon.costs },
    { href: "/policy", key: "policy", icon: Icon.policy },
    { href: "/guardrails", key: "guardrails", icon: Icon.guardrails },
    { href: "/org", key: "org", icon: Icon.org },
    { href: "/roles", key: "roles", icon: Icon.roles },
    { href: "/integrations", key: "integrations", icon: Icon.integrations },
  ] },
];

export function Shell({ children }: { children: ReactNode }) {
  const { lang, setLang, t } = useI18n();
  const place = usePlace();
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [source, setSource] = useState("https://github.com/ma-pmo/ma-pmo-ext");
  useEffect(() => setSource(sourceUrl()), []);
  const [apiUp, setApiUp] = useState<boolean | null>(null);
  const [pending, setPending] = useState(0);
  const [stopped, setStopped] = useState(false);
  const [me, setMe] = useState<{ subject: string; auth_enabled: boolean; roles?: string[]; read_only?: boolean } | null>(null);
  // OIDC sign-in (MA_PMO_AUTH_MODE=oidc): until a token is there, a sign-in card instead of pages
  const [auth, setAuth] = useState<AuthConfig | null>(null);
  const [gate, setGate] = useState<"checking" | "open" | "signin">("checking");
  const [denied, setDenied] = useState(false);
  useEffect(() => {
    authConfig(apiBase()).then(async (cfg) => {
      setAuth(cfg);
      if (cfg.mode !== "oidc" && cfg.mode !== "unknown") forget();
      if (cfg.mode !== "oidc" || path === "/auth/callback" || idToken()) return setGate("open");
      setGate((await refresh(cfg).catch(() => false)) ? "open" : "signin");
    });
  }, [path]);
  const admin = !!me && !me.read_only && (!me.auth_enabled || (me.roles ?? []).includes("admin"));
  const toggleStop = async () => {
    if (!stopped && !window.confirm(t.pol.confirmStop)) return;
    try { const s = await api.setStop({ all: !stopped }); setStopped(!!s.all); } catch { /* shown on the policy page */ }
  };

  useEffect(() => {
    let alive = true;
    const poll = async () => {
      try {
        await api.health();
      } catch {
        if (alive) setApiUp(false);
        return;
      }
      if (alive) setApiUp(true);
      // a caller without access still has a working API: only the count is left out
      api.approvals().then((items) => alive && setPending(items.length)).catch(() => {});
      api.stop().then((s: { all: boolean }) => alive && setStopped(!!s.all)).catch(() => {});
    };
    poll();
    api.whoami().then((w) => alive && setMe(w)).catch(() => {
      // signed in, but no group gives a role here: say so, with a way to sign out
      authConfig(apiBase()).then((cfg) => alive && cfg.mode === "oidc" && idToken() && setDenied(true));
    });
    const id = setInterval(poll, 15000);
    return () => { alive = false; clearInterval(id); };
  }, [path]);

  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const current = GROUPS.flatMap((g) => g.items).find((i) => i.href === path);

  return (
    <div className="app">
      {open && <div className="backdrop" onClick={() => setOpen(false)} aria-hidden="true" />}
      <aside className={`sidebar ${open ? "open" : ""}`} aria-label={t.shell.menu}>
        <a className="brand" href="/">
          <img src="/logo.png" alt="" />
          <span><b>MA-PMO</b><small>{t.shell.subtitle}</small></span>
        </a>
        {place.workspaces.length > 0 && (
          <div className="place">
            <label>
              <span>{t.shell.workspace}</span>
              <select value={place.workspace} onChange={(e) => place.setWorkspace(e.target.value)}>
                {place.workspaces.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>
            </label>
            {place.portfolios.length > 0 && (
              <label>
                <span>{t.shell.portfolio}</span>
                <select value={place.portfolio} onChange={(e) => place.setPortfolio(e.target.value)}>
                  {place.portfolios.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
            )}
          </div>
        )}
        {GROUPS.map((g) => (
          <div className="nav-group" key={g.key}>
            <span>{t.nav.groups[g.key]}</span>
            {g.items.map((it) => (
              <a key={it.href} href={it.href} className={`nav-item ${path === it.href ? "active" : ""}`}
                aria-current={path === it.href ? "page" : undefined}>
                <it.icon />
                {t.nav[it.key]}
                {it.key === "approvals" && pending > 0 && <span className="count">{pending}</span>}
              </a>
            ))}
          </div>
        ))}
        <div className="sidebar-foot">
          <a href="https://github.com/ma-pmo/ma-pmo-ext" target="_blank" rel="noreferrer">{t.shell.github}</a>
          {" · "}
          <a href="https://pypi.org/project/ma-pmo/" target="_blank" rel="noreferrer">PyPI</a>
          {/* Appropriate Legal Notices (AGPL section 5d; ADDITIONAL_TERMS.md, term 1) */}
          <p className="legal">
            Copyright © 2026 myeongjin.ji. {t.shell.noWarranty}{" "}
            <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/LICENSE" target="_blank" rel="noreferrer">AGPL-3.0-or-later</a>
            {" · "}
            <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/ADDITIONAL_TERMS.md" target="_blank" rel="noreferrer">{t.shell.terms}</a>
            {" · "}
            <a href={source} target="_blank" rel="noreferrer">{t.shell.source}</a>
          </p>
        </div>
      </aside>

      <div className="main">
        <header className="topbar">
          <button className="ghost sm menu-btn" onClick={() => setOpen((v) => !v)} aria-label={t.shell.menu}>
            <Icon.menu />
          </button>
          <span className="crumb">{current ? t.nav[current.key] : "MA-PMO"}</span>
          <span className="spacer" />
          {stopped && <a className="badge red tip" data-tip={t.shellStop.tip} href="/policy">{t.shellStop.on}</a>}
          {admin && (
            <button className={`sm ${stopped ? "" : "ghost"} stop-btn`} onClick={toggleStop}
              aria-pressed={stopped} title={t.pol.stopTitle}>
              {stopped ? t.pol.resume : t.pol.stopTitle}
            </button>
          )}
          {me && (me.read_only
            ? <a className="badge accent tip" data-tip={t.shell.readOnlyTip}
                href="https://github.com/ma-pmo/ma-pmo-ext#quick-start" target="_blank" rel="noreferrer">{t.shell.readOnly}</a>
            : me.auth_enabled
            ? <span className="row">
                <span className="badge accent">{me.subject}</span>
                {auth?.mode === "oidc" && idToken() && (
                  <button className="sm ghost" onClick={() => signOut(auth)}>{t.signIn.signOut}</button>
                )}
              </span>
            : <span className="badge amber tip" data-tip={t.shell.authOffTip}>{t.shell.authOff}</span>)}
          <span className={`status ${apiUp === null ? "" : apiUp ? "up" : "down"}`}
            title={apiUp === false ? t.shell.apiDown : t.shell.apiUp}>
            <i /><span className="status-label">{apiUp === false ? t.shell.apiDown : t.shell.apiUp}</span>
          </span>
          <div className="row" role="group" aria-label={t.langLabel}>
            {LANGS.map((l) => (
              <button key={l.code} className={`sm ${lang === l.code ? "" : "ghost"}`}
                aria-pressed={lang === l.code} onClick={() => setLang(l.code)}>
                {l.label}
              </button>
            ))}
          </div>
        </header>
        <main className="content">
          {gate === "signin" && auth ? (
            <div className="card sign-in">
              <h2>{t.signIn.title}</h2>
              <p className="muted">{t.signIn.body}</p>
              <button onClick={() => signIn(auth)}>{t.signIn.button}</button>
            </div>
          ) : denied && auth ? (
            <div className="card sign-in">
              <h2>{signedIn()?.subject}</h2>
              <p className="muted">{t.signIn.noAccess}</p>
              <button className="ghost" onClick={() => signOut(auth)}>{t.signIn.signOut}</button>
            </div>
          ) : gate === "checking" ? null : children}
        </main>
      </div>
    </div>
  );
}

export function PageHeader({ title, desc, actions }: { title: string; desc?: string; actions?: ReactNode }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        {desc && <p>{desc}</p>}
      </div>
      {actions && <div className="actions">{actions}</div>}
    </div>
  );
}

// A failed request, shown where the page's content would be.
export function ErrorCard({ label, children }: { label: ReactNode; children: ReactNode }) {
  return <div className="card" style={{ color: "var(--red)" }}>{label}: {children}</div>;
}

export function Card({ title, desc, actions, children, flush, className = "" }: {
  title?: ReactNode; desc?: ReactNode; actions?: ReactNode; children: ReactNode; flush?: boolean; className?: string;
}) {
  return (
    <section className={`card ${flush ? "flush" : ""} ${className}`}>
      {(title || actions) && (
        <div className="card-header">
          <div>
            {title && <h2>{title}</h2>}
            {desc && <p>{desc}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  );
}

export function Stat({ icon, label, value, sub, tip }: {
  icon: ReactNode; label: string; value: ReactNode; sub?: ReactNode; tip?: string;
}) {
  return (
    <div className="card stat">
      <div className="label"><span className="icon">{icon}</span>{tip ? <span className="tip" data-tip={tip}>{label}</span> : label}</div>
      <div className="value">{value}</div>
      {sub && <div className="sub">{sub}</div>}
    </div>
  );
}
