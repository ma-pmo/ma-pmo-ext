// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
"use client";
// Who is using the dashboard (GET /auth/whoami), and the name decisions carry when auth is off.
import { useEffect, useState } from "react";
import { api } from "./api";

export const LOCAL_APPROVER = "demo-approver@example.com";
export type Me = { subject: string; auth_enabled: boolean; roles?: string[]; read_only?: boolean };

export function useMe(): Me | null {
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => { api.whoami().then(setMe).catch(() => setMe(null)); }, []);
  return me;
}

export const isAdmin = (me: Me | null) =>
  !!me && !me.read_only && (!me.auth_enabled || (me.roles ?? []).includes("admin"));
