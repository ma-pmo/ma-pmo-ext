// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// App shell: a top bar with five menu entries, where you are, status and language; legal notice below.
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api, apiBase, sourceUrl, onStopChange } from "../lib/api";
import { authConfig, forget, idToken, refresh, signIn, signedIn, signOut, type AuthConfig } from "../lib/oidc";
import { useI18n } from "../lib/i18n";
import { usePlace } from "../lib/place";
import { isAdmin, type Me } from "../lib/me";
import type { Lang, Messages } from "../lib/messages";
import { Select } from "./select";
import { useAsk } from "./ask";

const LANGS: { code: Lang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "ko", label: "한국어" },
  { code: "zh", label: "简体中文" },
  { code: "ja", label: "日本語" },
];

// Five menu entries; every other page belongs to one of them and links back to it.
type Section = keyof Messages["sc"]["menu"];
const MENU: { key: Section; href: string; pages: string[] }[] = [
  { key: "today", href: "/", pages: ["/case", "/approvals", "/inbox"] },
  { key: "projects", href: "/projects", pages: ["/raid", "/resources"] },
  { key: "agents", href: "/agents", pages: ["/scenarios", "/kpi"] },
  { key: "records", href: "/records", pages: ["/decisions", "/reports"] },
  { key: "settings", href: "/settings",
    pages: ["/policy", "/guardrails", "/roles", "/org", "/costs", "/integrations", "/workflows", "/evaluation"] },
];

function Languages() {
  const { lang, setLang, t } = useI18n();
  return (
    <div className="langs">
      <Select className="input place" aria-label={t.langLabel} value={lang}
        onChange={(e) => setLang(e.target.value as Lang)}>
        {LANGS.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
      </Select>
    </div>
  );
}

export function Shell({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const place = usePlace();
  const ask = useAsk();
  // a static export serves /projects/index.html as /projects/
  const path = usePathname().replace(/(.)\/$/, "$1");
  const [source, setSource] = useState("https://github.com/ma-pmo/ma-pmo-ext");
  useEffect(() => setSource(sourceUrl()), []);
  const [apiUp, setApiUp] = useState<boolean | null>(null);
  const [pending, setPending] = useState(0);
  const [stopped, setStopped] = useState(false);
  useEffect(() => onStopChange(setStopped), []);
  const [me, setMe] = useState<Me | null>(null);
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
  const admin = isAdmin(me);
  const toggleStop = async () => {
    if (!stopped && !(await ask({ title: t.sc.agents.stopTitle, body: t.pol.confirmStop, yes: t.sc.agents.stop }))) return;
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
      api.approvals().then((items: { task_ref: string }[]) => alive && setPending(new Set(items.map((i) => i.task_ref)
        .filter((r) => r === place.portfolio || r.startsWith(`${place.portfolio}/`))).size)).catch(() => {});
      api.stop().then((s: { all: boolean }) => alive && setStopped(!!s.all)).catch(() => {});
    };
    poll();
    api.whoami().then((w) => alive && setMe(w)).catch(() => {
      // signed in, but no group gives a role here: say so, with a way to sign out
      authConfig(apiBase()).then((cfg) => alive && cfg.mode === "oidc" && idToken() && setDenied(true));
    });
    const id = setInterval(poll, 15000);
    return () => { alive = false; clearInterval(id); };
  }, [path, place.portfolio]);

  const section = MENU.find((m) => m.href === path || m.pages.includes(path));

  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="/"><img src="/logo.png" alt="" /><b>MA-PMO</b></a>
        <nav className="menu" aria-label={t.shell.menu}>
          {MENU.map((m) => (
            <a key={m.key} href={m.href} className={section?.key === m.key ? "on" : ""}
              aria-current={path === m.href ? "page" : undefined}>
              {t.sc.menu[m.key]}{m.key === "today" && pending > 0 && <span className="count">{pending}</span>}</a>))}
        </nav>
        {(place.workspaces.length > 1 || place.portfolios.length > 1) && (
          <div className="places">
            {place.workspaces.length > 1 && (
              <Select className="input place" aria-label={t.shell.workspace} value={place.workspace}
                onChange={(e) => place.setWorkspace(e.target.value)}>
                {place.workspaces.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </Select>)}
            {place.portfolios.length > 1 && (
              <Select className="input place" aria-label={t.shell.portfolio} value={place.portfolio}
                onChange={(e) => place.setPortfolio(e.target.value)}>
                {place.portfolios.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </Select>)}
          </div>)}
        <div className="tools">
          {stopped && <a className="badge red tip" data-tip={t.shellStop.tip} href="/agents">{t.shellStop.on}</a>}
          {admin && (
            <button className={`sm ${stopped ? "" : "ghost"} stop-btn`} onClick={toggleStop}
              aria-pressed={stopped} title={t.sc.agents.stopDesc}>
              {stopped ? t.pol.resume : t.sc.agents.stop}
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
          {apiUp === false && <span className="status down"><i />{t.shell.apiDown}</span>}
          <Languages />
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
          ) : gate === "checking" ? null : (<>
            {section && path !== section.href && (
              <a className="back" href={section.href}>← {t.sc.back(t.sc.menu[section.key])}</a>)}
            {children}
          </>)}
        </main>
      <footer className="foot">
        <Languages />
        <span>
          <a href="https://github.com/ma-pmo/ma-pmo-ext" target="_blank" rel="noreferrer">{t.shell.github}</a>
          {" · "}
          <a href="https://pypi.org/project/ma-pmo/" target="_blank" rel="noreferrer">PyPI</a>
        </span>
        {/* Appropriate Legal Notices (AGPL section 5d; ADDITIONAL_TERMS.md, term 1) */}
        <p className="legal">
          Copyright © 2026 myeongjin.ji. {t.shell.noWarranty}{" "}
          <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/LICENSE" target="_blank" rel="noreferrer">AGPL-3.0-or-later</a>
          {" · "}
          <a href="https://github.com/ma-pmo/ma-pmo-ext/blob/main/ADDITIONAL_TERMS.md" target="_blank" rel="noreferrer">{t.shell.terms}</a>
          {" · "}
          <a href={source} target="_blank" rel="noreferrer">{t.shell.source}</a>
        </p>
      </footer>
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
