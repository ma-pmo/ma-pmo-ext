// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
// Small inline icon set (stroke icons, 18px) so the dashboard needs no icon dependency.
import type { ReactNode } from "react";

function Svg({ children, size = 18 }: { children: ReactNode; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  );
}

export const Icon = {
  dashboard: () => <Svg><rect x="3" y="3" width="7" height="9" rx="1.5" /><rect x="14" y="3" width="7" height="5" rx="1.5" /><rect x="14" y="12" width="7" height="9" rx="1.5" /><rect x="3" y="16" width="7" height="5" rx="1.5" /></Svg>,
  scenarios: () => <Svg><path d="M5 3l14 9-14 9V3z" /></Svg>,
  workflows: () => <Svg><rect x="2" y="4" width="6" height="5" rx="1" /><rect x="16" y="4" width="6" height="5" rx="1" /><rect x="9" y="15" width="6" height="5" rx="1" /><path d="M8 6.5h8M5 9v3.5h7V15M19 9v3.5h-7" /></Svg>,
  costs: () => <Svg><circle cx="12" cy="12" r="9" /><path d="M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-3 .9-3 2s1.3 1.7 3 2 3 .9 3 2-1.3 2-3 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2" /></Svg>,
  approvals: () => <Svg><path d="M9 11l3 3L22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></Svg>,
  decisions: () => <Svg><path d="M12 3v18M5 21h14" /><path d="M4 8h16" /><path d="M7 8l-3 6a3 3 0 0 0 6 0L7 8zM17 8l-3 6a3 3 0 0 0 6 0l-3-6z" /></Svg>,
  inbox: () => <Svg><path d="M3 13l3-8h12l3 8" /><path d="M3 13v6h18v-6h-5l-1.5 3h-5L8 13H3z" /></Svg>,
  org: () => <Svg><path d="M4 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16M14 9h5a1 1 0 0 1 1 1v11M3 21h18M8 8h2M8 12h2M8 16h2M17 13h0M17 17h0" /></Svg>,
  roles: () => <Svg><circle cx="8" cy="8" r="3" /><circle cx="17" cy="9" r="2.5" /><path d="M2.5 20a5.5 5.5 0 0 1 11 0M14 20a4 4 0 0 1 7.5-2" /></Svg>,
  policy: () => <Svg><path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6l8-3z" /></Svg>,
  guardrails: () => <Svg><path d="M4 6h16M4 12h16M4 18h10" /><path d="M18 16l2 2 3-4" /></Svg>,
  projects: () => <Svg><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" /><path d="M7 13h6M7 16h10" /></Svg>,
  resources: () => <Svg><path d="M4 4h4v4H4zM10 4h4v4h-4zM16 4h4v4h-4zM4 10h4v4H4zM10 10h4v4h-4zM4 16h4v4H4z" /></Svg>,
  raid: () => <Svg><path d="M4 4h16v16H4z" /><path d="M12 4v16M4 12h16" /></Svg>,
  kpi: () => <Svg><path d="M4 20V10M10 20V4M16 20v-8M22 20H2" /></Svg>,
  evaluation: () => <Svg><path d="M3 3v18h18" /><path d="M7 15l4-4 3 3 5-6" /></Svg>,
  reports: () => <Svg><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z" /><path d="M14 3v6h6" /><path d="M8 13h8M8 17h5" /></Svg>,
  integrations: () => <Svg><path d="M9 7H6a3 3 0 0 0 0 6h3" /><path d="M15 7h3a3 3 0 0 1 0 6h-3" /><path d="M8 10h8" /><path d="M12 17v4" /></Svg>,
  menu: () => <Svg><path d="M3 6h18M3 12h18M3 18h18" /></Svg>,
  refresh: () => <Svg size={16}><path d="M21 12a9 9 0 1 1-3-6.7L21 8" /><path d="M21 3v5h-5" /></Svg>,
  download: () => <Svg size={16}><path d="M12 3v12" /><path d="M7 10l5 5 5-5" /><path d="M5 21h14" /></Svg>,
  external: () => <Svg size={16}><path d="M14 4h6v6" /><path d="M20 4l-9 9" /><path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5" /></Svg>,
  clock: () => <Svg size={16}><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></Svg>,
  coins: () => <Svg size={16}><ellipse cx="12" cy="6" rx="7" ry="3" /><path d="M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6" /><path d="M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" /></Svg>,
  alert: () => <Svg size={16}><path d="M12 3l10 18H2L12 3z" /><path d="M12 10v4M12 18h.01" /></Svg>,
  users: () => <Svg size={16}><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><path d="M16 4a3.5 3.5 0 0 1 0 7M18 20a6 6 0 0 0-3-5.2" /></Svg>,
  trend: () => <Svg size={16}><path d="M3 17l6-6 4 4 8-8" /><path d="M14 7h7v7" /></Svg>,
  gate: () => <Svg size={16}><path d="M4 21V5a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v16" /><path d="M2 21h20M9 12h.01" /></Svg>,
};
