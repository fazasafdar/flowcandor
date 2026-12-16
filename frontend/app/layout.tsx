import type { Metadata } from "next";
import type { ReactNode } from "react";

import "./globals.css";
import { MainNav } from "../components/ui/MainNav";

export const metadata: Metadata = {
  title: { default: "FlowCandor", template: "%s · FlowCandor" },
  description: "FlowCandor client preview: team-level engineering activity, shown with sample data.",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en-GB">
      <body>
        <header className="app-bar">
          <div className="app-bar__inner">
            <span className="brand">
              <span className="brand__mark" aria-hidden="true" />
              FlowCandor
            </span>
            <MainNav />
            <span className="app-bar__tag">Client preview</span>
          </div>
        </header>
        <main className="page">{children}</main>
      </body>
    </html>
  );
}
