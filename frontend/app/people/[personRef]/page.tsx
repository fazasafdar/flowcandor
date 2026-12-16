import type { Metadata } from "next";

import { PeopleView } from "../../../components/people/PeopleView";
import { parsePeriod } from "../../../lib/periods";

export const metadata: Metadata = { title: "People" };

interface PersonPageProps {
  params: Promise<{ personRef: string }>;
  searchParams: Promise<{ period?: string | string[] }>;
}

/** /people/demo-qa-1?period=30d: the person and period come from the web address. */
export default async function PersonPage({ params, searchParams }: PersonPageProps) {
  const { personRef } = await params;
  const { period } = await searchParams;
  return <PeopleView personRef={personRef} period={parsePeriod(period)} />;
}