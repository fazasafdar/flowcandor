"use client";

import { useRouter } from "next/navigation";

import type { OverviewRequest } from "../../lib/api";
import { formatDate, formatRange } from "../../lib/dates";
import { plural } from "../../lib/format";
import { overviewAddress } from "../../lib/overviewAddress";
import { DEFAULT_PERIOD } from "../../lib/periods";
import { useOverview } from "../../lib/useOverview";
import { DashboardSkeleton, ErrorState, InlineAlert, Note } from "../ui/States";
import { ActivityTrend } from "./ActivityTrend";
import { DateRangeControl, type RangeSelection } from "./DateRangeControl";
import { ProjectsPanel } from "./ProjectsPanel";
import { QAPanel } from "./QAPanel";
import { RisksPanel } from "./RisksPanel";
import { SampleDataBanner } from "../ui/SampleDataBanner";
import { SummaryTiles } from "./SummaryTiles";
import { SyncStatus } from "../ui/SyncStatus";
import { WorkStatusPanel } from "./WorkStatusPanel";

interface OverviewDashboardProps {
  request?: OverviewRequest; // from the web address; the 7-day default when the address has none
}

export function OverviewDashboard({ request = { period: DEFAULT_PERIOD } }: OverviewDashboardProps) {
  const router = useRouter();
  const overview = useOverview(request);
  const { data } = overview;
  const selection: RangeSelection = "period" in request ? request.period : "custom";

  if (!data) {
    if (overview.status === "error") return <ErrorState message={overview.error.message} onRetry={overview.retry} />;
    return <DashboardSkeleton />;
  }

  const { meta } = data;
  const applied = { start: meta.applied_range.start, end: meta.applied_range.end };
  const atLatest = applied.end === meta.available_range.latest;
  const asOfText = atLatest ? "as of the last sync" : `as of the end of ${formatDate(applied.end)}`;
  const updating = overview.status === "loading";

  function selectRange(_next: RangeSelection, nextRequest: OverviewRequest) {
    router.push(overviewAddress(nextRequest), { scroll: false });
  }

  return (
    <>
      <SampleDataBanner source={meta.data_source} />

      <div className="page-head">
        <div>
          <p className="eyebrow">
            {meta.organization_name} · {meta.team_name}
          </p>
          <h1 className="page-head__title">CEO Overview</h1>
          <p className="page-head__range">
            {formatRange(applied)} · {plural(meta.applied_range.days, "day")}
            <span className="page-head__status" role="status" aria-live="polite">
              {updating ? "Updating…" : ""}
            </span>
          </p>
        </div>
        <DateRangeControl
          key={`${applied.start}:${applied.end}:${selection}`}
          selection={selection}
          applied={applied}
          earliest={meta.available_range.earliest}
          latest={meta.available_range.latest}
          onSelect={selectRange}
        />
      </div>

      <SyncStatus meta={meta} />

      {meta.applied_range.notes.length > 0 ? <Note>{meta.applied_range.notes.join(" ")}</Note> : null}
      {overview.status === "error" ? (
        <InlineAlert onRetry={overview.retry}>
          {overview.error.message} Showing the previously loaded period.
        </InlineAlert>
      ) : null}

      <div className="dashboard" aria-busy={updating}>
        {data.is_quiet_period ? (
          <Note>
            No GitHub or Jira activity was recorded in this period. Quiet periods are shown as they are, without
            estimates.
          </Note>
        ) : null}

        <SummaryTiles data={data} />

        <div className="grid grid--2-1">
          <ActivityTrend data={data} />
          <WorkStatusPanel data={data} />
        </div>

        <div className="grid grid--2-1">
          <ProjectsPanel projects={data.projects} />
          <RisksPanel risks={data.risks} asOfText={asOfText} />
        </div>

        <QAPanel data={data} asOfText={asOfText} />
      </div>

      <footer className="page-foot">
        <p>
          <strong>Evidence, not judgment.</strong> This overview shows team-level facts only. It contains no
          individual scores, rankings or performance ratings, and no Slack message content.
        </p>
        <p className="muted">
          Not part of this preview: live GitHub and Jira connections, developer profiles, Slack team health signals,
          the daily Slack digest and sign-in.
        </p>
      </footer>
    </>
  );
}