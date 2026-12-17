import type { Metadata } from "next";

import { PeopleView } from "../../../components/people/PeopleView";
import { parsePage } from "../../../lib/pageNumber";
import { parsePeriod } from "../../../lib/periods";

export const metadata: Metadata = { title: "People" };

interface PersonPageProps {
  params: Promise<{ personRef: string }>;
  searchParams: Promise<{ period?: string | string[]; page?: string | string[] }>;
}

/** /people/demo-qa-1?period=30d&page=2: the person, period and records page come from the web address. */
export default async function PersonPage({ params, searchParams }: PersonPageProps) {
  const { personRef } = await params;
  const { period, page } = await searchParams;
  return <PeopleView personRef={personRef} period={parsePeriod(period)} page={parsePage(page)} />;
}