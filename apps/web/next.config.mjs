// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
/** @type {import('next').NextConfig} */
// MA_PMO_STATIC_EXPORT=1 builds plain HTML/JS files (out/) with no Next server, for the public
// demo (deploy/demo): nothing of Next runs on the internet there. Otherwise a standalone server
// for the Docker image.
const staticExport = !!process.env.MA_PMO_STATIC_EXPORT;
const nextConfig = {
  // standalone output for a slim Docker image
  output: staticExport ? "export" : "standalone",
  // one folder per page (projects/index.html), so a plain file server finds every page
  trailingSlash: staticExport,
  env: {
    // FastAPI backend URL (must be reachable from the browser; inlined at build time)
    NEXT_PUBLIC_API_BASE: process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000",
  },
};

export default nextConfig;
