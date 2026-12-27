// Copyright (C) 2026 myeongjin.ji
// SPDX-License-Identifier: AGPL-3.0-or-later
// Additional terms under AGPL section 7 apply: see ADDITIONAL_TERMS.md
import "./globals.css";
import type { ReactNode } from "react";
import Script from "next/script";
import { AskProvider } from "./components/ask";
import { Shell } from "./components/shell";
import { LanguageProvider } from "./lib/i18n";
import { PlaceProvider } from "./lib/place";

export const metadata = {
  title: "MA-PMO Admin",
  description: "Multi-Agent PMO — portfolio status · KPIs · HITL approvals · evaluation",
  icons: { icon: "/logo.png" },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        {/* the API address set when the container runs; before the app reads it */}
        <Script src="/runtime-config.js" strategy="beforeInteractive" />
        <LanguageProvider>
          <PlaceProvider>
            <AskProvider><Shell>{children}</Shell></AskProvider>
          </PlaceProvider>
        </LanguageProvider>
      </body>
    </html>
  );
}
