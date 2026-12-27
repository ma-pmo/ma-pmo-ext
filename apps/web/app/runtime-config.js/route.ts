// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// The API address and key the browser uses, read when the container runs, so one published
// image works behind any address: MA_PMO_API_BASE and MA_PMO_API_KEY. MA_PMO_SOURCE_URL is
// where people get the source of this installation (AGPL section 13). Without them the values
// inlined at build time (NEXT_PUBLIC_API_BASE, NEXT_PUBLIC_API_KEY) stay. Loaded by the root
// layout before the app starts; lib/api.ts reads window.__MA_PMO__.
export const dynamic = "force-dynamic";

export function GET() {
  const config: Record<string, string> = {};
  if (process.env.MA_PMO_API_BASE) config.apiBase = process.env.MA_PMO_API_BASE.replace(/\/+$/, "");
  if (process.env.MA_PMO_API_KEY) config.apiKey = process.env.MA_PMO_API_KEY;
  if (/^https?:\/\//.test(process.env.MA_PMO_SOURCE_URL ?? "")) config.sourceUrl = process.env.MA_PMO_SOURCE_URL!;
  return new Response(`window.__MA_PMO__ = ${JSON.stringify(config)};\n`, {
    headers: { "Content-Type": "application/javascript; charset=utf-8", "Cache-Control": "no-store" },
  });
}
