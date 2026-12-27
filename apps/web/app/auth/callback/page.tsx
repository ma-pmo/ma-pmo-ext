// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Where the identity provider sends people back after sign-in (MA_PMO_AUTH_MODE=oidc).
import { useEffect, useState } from "react";
import { apiBase } from "../../lib/api";
import { useI18n } from "../../lib/i18n";
import { authConfig, finishSignIn } from "../../lib/oidc";

export default function Callback() {
  const { t } = useI18n();
  const [error, setError] = useState("");
  useEffect(() => {
    authConfig(apiBase())
      .then(finishSignIn)
      .then((to) => window.location.replace(to))
      .catch((e) => setError(String(e?.message || e)));
  }, []);
  return (
    <div className="card">
      {error ? <><h2>{t.signIn.failed}</h2><p className="muted">{error}</p><a href="/">{t.signIn.again}</a></>
        : <p className="muted">{t.signIn.finishing}</p>}
    </div>
  );
}
