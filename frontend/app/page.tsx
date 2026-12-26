import type { Metadata } from "next";

import { OverviewDashboard } from "../components/overview/OverviewDashboard";
import { parseOverviewRequest } from "../lib/overviewAddress";

export const metadata: Metadata = { title: "CEO Overview" };

interface OverviewPageProps {
  searchParams: Promise<{ period?: string | string[]; start?: string | string[]; end?: string | string[] }>;
}

/** "/?period=30d" or "/?start=…&end=…": the period or Custom dates come from the web address. */
export default async function OverviewPage({ searchParams }: OverviewPageProps) {
  return <OverviewDashboard request={parseOverviewRequest(await searchParams)} />;
}