# Copyright (C) 2026 myeongjin.ji
# SPDX-License-Identifier: AGPL-3.0-or-later
# Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"""Built-in OIDC sign-in (roadmap 18 step 1): tokens are checked, groups become roles."""
from __future__ import annotations

import time

import pytest

jwt = pytest.importorskip("jwt")
pytest.importorskip("cryptography")

from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from jwt.algorithms import RSAAlgorithm  # noqa: E402

from ma_pmo.api.auth import AuthConfigError, AuthMiddleware, build_authenticator  # noqa: E402
from ma_pmo.api.main import auth_config, language, whoami  # noqa: E402
from ma_pmo.api.oidc import OidcAuthenticator, parse_role_map  # noqa: E402
from ma_pmo.api.routers import approvals  # noqa: E402
from ma_pmo.core.config import Settings  # noqa: E402

ISSUER = "https://idp.example.test/realms/pmo"
CLIENT = "ma-pmo-dashboard"
ROLE_MAP = "pmo-admins=admin,pmo-staff=viewer+operator,acme-approvers=acme/approver"


def _key(kid: str):  # type: ignore[no-untyped-def]
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = RSAAlgorithm.to_jwk(private.public_key(), as_dict=True)
    jwk.update(kid=kid, use="sig", alg="RS256")
    return private, jwk


KEY, JWK = _key("k1")
OTHER, _ = _key("k1")  # same key id, different key: a forged signature


class Provider:
    """The discovery document and key set an identity provider serves, counting reads."""

    def __init__(self) -> None:
        self.jwks = {"keys": [JWK]}
        self.reads: list[str] = []

    def __call__(self, url: str) -> dict:
        self.reads.append(url)
        if url.endswith("/.well-known/openid-configuration"):
            return {"issuer": ISSUER, "jwks_uri": f"{ISSUER}/certs"}
        return self.jwks


def _token(key=KEY, kid="k1", alg="RS256", **claims) -> str:  # type: ignore[no-untyped-def]
    now = int(time.time())
    body = {"iss": ISSUER, "aud": CLIENT, "sub": "u-1", "email": "ana@example.test",
            "iat": now, "exp": now + 300, "groups": ["pmo-staff"]}
    body.update(claims)
    return jwt.encode({k: v for k, v in body.items() if v is not None}, key, algorithm=alg,
                      headers={"kid": kid})


def _auth(provider: Provider | None = None) -> OidcAuthenticator:
    return OidcAuthenticator(ISSUER, CLIENT, ROLE_MAP, fetch=provider or Provider())


def _client(auth: OidcAuthenticator) -> TestClient:
    app = FastAPI()
    app.add_middleware(AuthMiddleware, authenticator=auth)
    app.middleware("http")(language)
    app.include_router(approvals.router)
    app.get("/auth/whoami")(whoami)
    app.get("/auth/config")(auth_config)
    return TestClient(app)


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_groups_become_roles_everywhere_and_per_workspace():
    auth = _auth()
    p = auth.principal(jwt.decode(_token(groups=["pmo-staff", "acme-approvers", "unknown"]),
                                  options={"verify_signature": False}))
    assert p.subject == "ana@example.test"
    assert p.roles == {"viewer", "operator"}
    assert p.memberships == {"acme": {"approver"}}
    # Keycloak's full group paths ("/pmo-admins") map like the bare name
    assert auth.principal({"email": "x@y", "groups": ["/pmo-admins"]}).roles == {"admin"}
    # a nested claim, e.g. Keycloak realm roles
    nested = OidcAuthenticator(ISSUER, CLIENT, ROLE_MAP, groups_claim="realm_access.roles",
                               fetch=Provider())
    assert nested.principal({"email": "x@y",
                             "realm_access": {"roles": ["pmo-admins"]}}).roles == {"admin"}


def test_a_valid_token_signs_in_with_mapped_roles():
    client = _client(_auth())
    me = client.get("/auth/whoami", headers=_bearer(_token())).json()
    assert me["subject"] == "ana@example.test" and me["roles"] == ["operator", "viewer"]
    assert client.get("/approvals", headers=_bearer(_token())).status_code == 200


@pytest.mark.parametrize("bad", [
    {"aud": "another-client"},
    {"iss": "https://evil.example.test"},
    {"exp": int(time.time()) - 3600},
    {"exp": None},
])
def test_tokens_for_someone_else_or_expired_are_refused(bad):
    client = _client(_auth())
    r = client.get("/approvals", headers=_bearer(_token(**bad)))
    assert r.status_code == 401


def test_forged_and_symmetric_tokens_are_refused():
    client = _client(_auth())
    assert client.get("/approvals", headers=_bearer(_token(key=OTHER))).status_code == 401
    # HS256 signed with the public key, the classic algorithm-confusion attack
    hs = jwt.encode({"iss": ISSUER, "aud": CLIENT, "email": "eve@x", "iat": int(time.time()),
                     "exp": int(time.time()) + 300, "groups": ["pmo-admins"]},
                    "a-secret-that-is-long-enough-for-hs256", algorithm="HS256",
                    headers={"kid": "k1"})
    assert client.get("/approvals", headers=_bearer(hs)).status_code == 401
    assert client.get("/approvals", headers=_bearer("not-a-jwt")).status_code == 401


def test_no_mapped_group_means_no_access_and_no_subject_means_no_sign_in():
    client = _client(_auth())
    assert client.get("/approvals", headers=_bearer(_token(groups=["guests"]))).status_code == 404
    assert client.get("/approvals", headers=_bearer(_token(email=None))).status_code == 401


def test_rotated_keys_are_read_again_and_an_unreachable_provider_is_a_401():
    provider = Provider()
    auth = _auth(provider)
    client = _client(auth)
    assert client.get("/approvals", headers=_bearer(_token())).status_code == 200
    new, new_jwk = _key("k2")
    provider.jwks = {"keys": [JWK, new_jwk]}
    auth._jwks_at -= 60  # past the refresh guard
    assert client.get("/approvals", headers=_bearer(_token(key=new, kid="k2"))).status_code == 200
    assert sum(u.endswith("/certs") for u in provider.reads) == 2

    def down(url: str) -> dict:
        raise OSError("connection refused")

    assert _client(_auth(down)).get(  # type: ignore[arg-type]
        "/approvals", headers=_bearer(_token())).status_code == 401


def test_config_is_checked_at_startup_and_published_without_secrets(monkeypatch):
    with pytest.raises(AuthConfigError):
        build_authenticator(Settings(MA_PMO_AUTH_MODE="oidc"))
    with pytest.raises(AuthConfigError):
        parse_role_map("pmo-admins=root")
    with pytest.raises(AuthConfigError):
        build_authenticator(Settings(MA_PMO_AUTH_MODE="oidc", MA_PMO_OIDC_ISSUER=ISSUER,
                                     MA_PMO_OIDC_AUDIENCE=CLIENT))
    ok = build_authenticator(Settings(MA_PMO_AUTH_MODE="oidc", MA_PMO_OIDC_ISSUER=ISSUER,
                                      MA_PMO_OIDC_AUDIENCE=CLIENT, MA_PMO_OIDC_ROLE_MAP=ROLE_MAP))
    assert isinstance(ok, OidcAuthenticator)
    import ma_pmo.api.main as main

    monkeypatch.setattr(main, "get_settings", lambda: Settings(
        MA_PMO_AUTH_MODE="oidc", MA_PMO_OIDC_ISSUER=ISSUER + "/", MA_PMO_OIDC_AUDIENCE=CLIENT,
        MA_PMO_OIDC_ROLE_MAP=ROLE_MAP))
    cfg = _client(_auth()).get("/auth/config").json()
    assert cfg == {"mode": "oidc", "read_only": False,
                   "oidc": {"issuer": ISSUER, "client_id": CLIENT,
                            "scope": "openid email profile"}}
