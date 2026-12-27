// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Sign-in at the organisation's identity provider when the API runs with MA_PMO_AUTH_MODE=oidc
// (roadmap 18, docs/AUTH.md). Authorization code with PKCE from the browser: a public client, no
// secret in the dashboard. The API publishes the issuer and client id at /auth/config; the ID
// token goes to the API as a Bearer token, kept in this tab's sessionStorage only.

export type AuthConfig = {
  mode: string;
  read_only?: boolean;
  oidc?: { issuer: string; client_id: string; scope: string };
};
type Discovery = {
  authorization_endpoint: string;
  token_endpoint: string;
  end_session_endpoint?: string;
};
type Tokens = { id_token: string; refresh_token?: string; exp: number };

const KEY = "ma-pmo.oidc";
const PENDING = "ma-pmo.oidc.pending";
const SKEW_S = 30;

const b64url = (bytes: Uint8Array) =>
  btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const random = (n = 32) => b64url(crypto.getRandomValues(new Uint8Array(n)));
const sha256 = async (text: string) =>
  b64url(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text))));

export function claims(token: string): Record<string, unknown> {
  const part = token.split(".")[1] || "";
  const text = atob(part.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(part.length / 4) * 4, "="));
  return JSON.parse(decodeURIComponent(escape(text)));
}

let configPromise: Promise<AuthConfig> | null = null;
export function authConfig(apiBase: string): Promise<AuthConfig> {
  configPromise ??= fetch(`${apiBase}/auth/config`, { cache: "no-store" })
    .then((r) => (r.ok ? r.json() : { mode: "unknown" }))
    .catch(() => ({ mode: "unknown" }));
  return configPromise;
}

const discoveries: Record<string, Promise<Discovery>> = {};
const discover = (issuer: string) =>
  (discoveries[issuer] ??= fetch(`${issuer}/.well-known/openid-configuration`).then((r) => {
    if (!r.ok) throw new Error(`identity provider: ${r.status}`);
    return r.json();
  }));

const stored = (): Tokens | null => {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) || "null");
  } catch {
    return null;
  }
};
const store = (t: { id_token: string; refresh_token?: string }) => {
  const exp = Number(claims(t.id_token).exp) || 0;
  sessionStorage.setItem(KEY, JSON.stringify({ id_token: t.id_token, refresh_token: t.refresh_token, exp }));
};

/** Forget this tab's sign-in, e.g. when the API no longer uses OIDC. */
export function forget() {
  if (typeof window !== "undefined") sessionStorage.removeItem(KEY);
}

/** The ID token to send, if this tab is signed in and it has not expired. */
export function idToken(): string {
  if (typeof window === "undefined") return "";
  const t = stored();
  return t && t.exp - SKEW_S > Date.now() / 1000 ? t.id_token : "";
}

export function signedIn(): { subject: string; name?: string } | null {
  const token = idToken();
  if (!token) return null;
  const c = claims(token);
  return { subject: String(c.email || c.preferred_username || c.sub), name: c.name ? String(c.name) : undefined };
}

/** A new ID token from the refresh token, when the provider gave one; false otherwise. */
export async function refresh(cfg: AuthConfig): Promise<boolean> {
  const t = stored();
  if (!cfg.oidc || !t?.refresh_token) return false;
  const d = await discover(cfg.oidc.issuer);
  const res = await fetch(d.token_endpoint, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ grant_type: "refresh_token", refresh_token: t.refresh_token, client_id: cfg.oidc.client_id }),
  });
  if (!res.ok) return false;
  const body = await res.json();
  if (!body.id_token) return false;
  store({ id_token: body.id_token, refresh_token: body.refresh_token || t.refresh_token });
  return true;
}

export async function signIn(cfg: AuthConfig, returnTo = window.location.pathname + window.location.search) {
  if (!cfg.oidc) return;
  const d = await discover(cfg.oidc.issuer);
  const verifier = random(48);
  const state = random();
  const nonce = random();
  sessionStorage.setItem(PENDING, JSON.stringify({ verifier, state, nonce, returnTo }));
  const url = new URL(d.authorization_endpoint);
  url.search = new URLSearchParams({
    response_type: "code",
    client_id: cfg.oidc.client_id,
    redirect_uri: `${window.location.origin}/auth/callback`,
    scope: cfg.oidc.scope,
    state,
    nonce,
    code_challenge: await sha256(verifier),
    code_challenge_method: "S256",
  }).toString();
  window.location.assign(url.toString());
}

/** On /auth/callback: trade the code for tokens, check state and nonce, return where to go. */
export async function finishSignIn(cfg: AuthConfig): Promise<string> {
  const pending = JSON.parse(sessionStorage.getItem(PENDING) || "null");
  sessionStorage.removeItem(PENDING);
  const params = new URLSearchParams(window.location.search);
  if (params.get("error")) throw new Error(params.get("error_description") || params.get("error") || "");
  if (!cfg.oidc || !pending || params.get("state") !== pending.state) throw new Error("sign-in state does not match");
  const d = await discover(cfg.oidc.issuer);
  const res = await fetch(d.token_endpoint, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "authorization_code",
      code: params.get("code") || "",
      redirect_uri: `${window.location.origin}/auth/callback`,
      client_id: cfg.oidc.client_id,
      code_verifier: pending.verifier,
    }),
  });
  if (!res.ok) throw new Error(`token: ${res.status} ${await res.text()}`);
  const body = await res.json();
  if (!body.id_token || claims(body.id_token).nonce !== pending.nonce) throw new Error("sign-in nonce does not match");
  store(body);
  return pending.returnTo && String(pending.returnTo).startsWith("/") && !String(pending.returnTo).startsWith("//")
    ? pending.returnTo : "/";
}

export async function signOut(cfg: AuthConfig) {
  const t = stored();
  sessionStorage.removeItem(KEY);
  if (!cfg.oidc) return window.location.assign("/");
  const d = await discover(cfg.oidc.issuer).catch(() => null);
  if (!d?.end_session_endpoint) return window.location.assign("/");
  const url = new URL(d.end_session_endpoint);
  const q = new URLSearchParams({ client_id: cfg.oidc.client_id, post_logout_redirect_uri: `${window.location.origin}/` });
  if (t?.id_token) q.set("id_token_hint", t.id_token);
  url.search = q.toString();
  window.location.assign(url.toString());
}
