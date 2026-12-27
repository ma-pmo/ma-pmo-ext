# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Built-in OIDC sign-in (`MA_PMO_AUTH_MODE=oidc`, roadmap 18 step 1, docs/AUTH.md).

The dashboard signs people in at the organisation's identity provider (authorization code with
PKCE) and sends the ID token it gets back as `Authorization: Bearer <token>`. The API checks the
token itself: signed by a key the issuer publishes (JWKS, asymmetric algorithms only), issued by
`MA_PMO_OIDC_ISSUER`, meant for `MA_PMO_OIDC_AUDIENCE` (the dashboard's client id), not expired.
The groups in the token become roles through `MA_PMO_OIDC_ROLE_MAP`:

    pmo-admins=admin,pmo-staff=viewer+operator,acme-approvers=acme/approver

A role written `workspace/role` applies in that workspace only, as for API keys. Groups not in
the map give nothing; memberships stored with `ma-pmo workspace grant` are added on top, keyed by
the token's subject claim (`MA_PMO_OIDC_SUBJECT_CLAIM`, default `email`).
"""
from __future__ import annotations

import json
import logging
import threading
import time
import urllib.request
from typing import Any

from fastapi import Request

from ma_pmo.core.config import Settings
from ma_pmo.core.workspace import ROLES

# never HS* (the client secret would sign tokens) and never "none"
log = logging.getLogger(__name__)
ALGORITHMS = ("RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512",
              "EdDSA")
LEEWAY_S = 60
DISCOVERY_TTL_S = 3600
JWKS_TTL_S = 3600
JWKS_REFRESH_S = 30


def _fetch_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=10) as r:  # noqa: S310 (configured https URL)
        data: dict[str, Any] = json.loads(r.read().decode("utf-8"))
        return data


def parse_role_map(spec: str) -> dict[str, tuple[frozenset[str], dict[str, frozenset[str]]]]:
    """`group=role+role,group=ws/role` -> group -> (roles everywhere, workspace -> roles)."""
    from ma_pmo.api.auth import AuthConfigError

    out: dict[str, tuple[frozenset[str], dict[str, frozenset[str]]]] = {}
    for entry in (e.strip() for e in spec.split(",")):
        if not entry:
            continue
        group, sep, roles_text = entry.rpartition("=")
        group = group.strip()
        if not sep or not group:
            raise AuthConfigError("each MA_PMO_OIDC_ROLE_MAP entry is group=role+role")
        roles: set[str] = set()
        where: dict[str, set[str]] = {}
        for item in (r.strip() for r in roles_text.split("+") if r.strip()):
            ws, _, role = item.rpartition("/")
            (where.setdefault(ws, set()) if ws else roles).add(role)
        granted = roles.union(*where.values())
        if not granted or granted - set(ROLES):
            raise AuthConfigError(f"MA_PMO_OIDC_ROLE_MAP '{group}': roles must be from "
                                  f"{', '.join(ROLES)} (optionally as workspace/role)")
        old_roles, old_where = out.get(group, (frozenset(), {}))
        merged = {w: old_where.get(w, frozenset()) | r for w, r in where.items()}
        out[group] = (old_roles | roles, {**old_where, **merged})
    return out


def _claim(claims: dict[str, Any], path: str) -> Any:
    """A claim by dotted path, e.g. `realm_access.roles`."""
    value: Any = claims
    for part in path.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(part)
    return value


class OidcAuthenticator:
    def __init__(self, issuer: str, audience: str, role_map: str, groups_claim: str = "groups",
                 subject_claim: str = "email", fetch: Any = None) -> None:
        from ma_pmo.api.auth import AuthConfigError

        try:
            import jwt  # noqa: F401
        except ImportError as e:  # pragma: no cover - depends on the extra
            raise AuthConfigError("MA_PMO_AUTH_MODE=oidc needs the oidc extra: "
                                  "pip install 'ma-pmo[oidc]'") from e
        if not issuer or not audience:
            raise AuthConfigError("MA_PMO_AUTH_MODE=oidc needs MA_PMO_OIDC_ISSUER and "
                                  "MA_PMO_OIDC_AUDIENCE")
        self.issuer = issuer.rstrip("/")
        self.audience = audience
        self.groups_claim = groups_claim or "groups"
        self.subject_claim = subject_claim or "email"
        self.role_map = parse_role_map(role_map)
        if not self.role_map:
            raise AuthConfigError("MA_PMO_AUTH_MODE=oidc needs MA_PMO_OIDC_ROLE_MAP (who gets "
                                  "which role); memberships alone can be added later")
        self._fetch = fetch or _fetch_json
        self._lock = threading.Lock()
        self._meta: dict[str, Any] | None = None
        self._meta_at = 0.0
        self._jwks: Any = None
        self._jwks_at = 0.0

    def _discover(self) -> dict[str, Any]:
        with self._lock:
            if self._meta is None or time.monotonic() - self._meta_at > DISCOVERY_TTL_S:
                meta = self._fetch(f"{self.issuer}/.well-known/openid-configuration")
                if str(meta.get("issuer", "")).rstrip("/") != self.issuer:
                    raise ValueError("discovery document names another issuer")
                self._meta, self._meta_at = meta, time.monotonic()
                self._jwks = None
            return self._meta

    def _keys(self, token: str) -> Any:
        """The issuer's public key for this token, re-reading the key set when the key id is
        new (the provider rotated its keys), at most every JWKS_REFRESH_S."""
        import jwt

        kid = jwt.get_unverified_header(token).get("kid")
        meta = self._discover()
        with self._lock:
            now = time.monotonic()
            stale = self._jwks is None or now - self._jwks_at > JWKS_TTL_S
            known = self._jwks is not None and any(k.key_id == kid for k in self._jwks.keys)
            if stale or (not known and now - self._jwks_at > JWKS_REFRESH_S):
                self._jwks = jwt.PyJWKSet.from_dict(self._fetch(meta["jwks_uri"]))
                self._jwks_at = now
            keys = [k for k in self._jwks.keys if kid is None or k.key_id == kid]
        if len(keys) != 1:
            raise jwt.InvalidKeyError("no single signing key matches the token")
        return keys[0].key

    def principal(self, claims: dict[str, Any]) -> Any:
        from ma_pmo.api.auth import Principal

        subject = _claim(claims, self.subject_claim)
        if not isinstance(subject, str) or not subject:
            return None
        groups = _claim(claims, self.groups_claim) or []
        if isinstance(groups, str):
            groups = [groups]
        roles: set[str] = set()
        where: dict[str, set[str]] = {}
        for g in groups:
            if not isinstance(g, str):
                continue
            mapped = self.role_map.get(g) or self.role_map.get(g.lstrip("/"))
            if mapped is None:
                continue
            roles |= mapped[0]
            for w, r in mapped[1].items():
                where.setdefault(w, set()).update(r)
        return Principal(subject, frozenset(roles), {w: frozenset(r) for w, r in where.items()})

    def verify(self, token: str) -> dict[str, Any]:
        import jwt

        header = jwt.get_unverified_header(token)
        if header.get("alg") not in ALGORITHMS:
            raise jwt.InvalidAlgorithmError(f"algorithm {header.get('alg')} is not accepted")
        claims: dict[str, Any] = jwt.decode(
            token, self._keys(token), algorithms=list(ALGORITHMS), audience=self.audience,
            issuer=self.issuer, leeway=LEEWAY_S,
            options={"require": ["exp", "iat", "iss", "aud"]})
        return claims

    def authenticate(self, request: Request) -> Any:
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("bearer "):
            return None
        token = header[7:].strip()
        if token.count(".") != 2:
            return None
        import jwt

        try:
            claims = self.verify(token)
        except jwt.PyJWTError as e:  # a bad token is "no credentials"
            log.info("OIDC token rejected: %s", e)
            return None
        except Exception as e:  # noqa: BLE001 - the IdP unreachable: still 401, never a 500
            log.warning("OIDC provider %s could not be read: %s", self.issuer, e)
            return None
        return self.principal(claims)


def from_settings(settings: Settings) -> OidcAuthenticator:
    return OidcAuthenticator(settings.oidc_issuer, settings.oidc_audience, settings.oidc_role_map,
                             settings.oidc_groups_claim, settings.oidc_subject_claim)
