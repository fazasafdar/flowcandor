"use client";

import type { PeriodCode } from "../../lib/peopleTypes";
import { PERIOD_OPTIONS } from "../../lib/periods";
import { usePersonActivity } from "../../lib/usePersonActivity";
import { SegmentedControl } from "../ui/SegmentedControl";
import { ErrorState } from "../ui/States";
import { SyncStatus } from "../ui/SyncStatus";
import { ActivityRecords } from "./ActivityRecords";
import { CurrentWork } from "./CurrentWork";
import { PeriodWindow } from "./PeriodWindow";
import { PersonSummaryTiles } from "./PersonSummaryTiles";
import { ReviewTurnaroundPanel } from "./ReviewTurnaroundPanel";

interface PersonActivityProps {
  personRef: string;
  period: PeriodCode;
  page: number;
  onPeriodChange: (period: PeriodCode) => void;
  onPageChange: (page: number) => void;
}

/** One person's activity for one period: period buttons, dates, numbers, current work and records. */
export function PersonActivity({ personRef, period, page, onPeriodChange, onPageChange }: PersonActivityProps) {
  const activity = usePersonActivity(personRef, period, page);

  return (
    <div className="person-activity">
      <SegmentedControl label="Period" options={PERIOD_OPTIONS} value={period} onChange={onPeriodChange} />

      {activity.status === "loading" ? (
        <p role="status" aria-live="polite">
          {activity.data ? "Updating…" : "Loading activity…"}
        </p>
      ) : null}

      {activity.status === "error" ? (
        <ErrorState
          title="This person's activity could not be loaded"
          message={activity.error.message}
          onRetry={activity.retry}
        />
      ) : null}

      {activity.data && activity.status !== "error" ? (
        <>
          <PeriodWindow range={activity.data.meta.applied_range} />
          <SyncStatus meta={activity.data.meta} />
          <PersonSummaryTiles summary={activity.data.summary} />
          <ReviewTurnaroundPanel figures={activity.data.review_turnaround} />
          <CurrentWork work={activity.data.current_work} timeZone={activity.data.meta.timezone} />
          <ActivityRecords
            records={activity.data.records}
            timeZone={activity.data.meta.timezone}
            onPageChange={onPageChange}
          />
        </>
      ) : null}
    </div>
  );
}