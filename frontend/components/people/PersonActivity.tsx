"use client";

import type { PeriodCode } from "../../lib/peopleTypes";
import { PERIOD_OPTIONS } from "../../lib/periods";
import { SyncStatus } from "../ui/SyncStatus";
import { PeriodWindow } from "./PeriodWindow";
import { usePersonActivity } from "../../lib/usePersonActivity";
import { SegmentedControl } from "../ui/SegmentedControl";
import { ErrorState } from "../ui/States";
import { PersonSummaryTiles } from "./PersonSummaryTiles";
import { CurrentWork } from "./CurrentWork";
import { ActivityRecords } from "./ActivityRecords";

interface PersonActivityProps {
  personRef: string;
  period: PeriodCode;
  onPeriodChange: (period: PeriodCode) => void;
}

/** One person's activity for one period: the period buttons and the summary tiles. */
export function PersonActivity({ personRef, period, onPeriodChange }: PersonActivityProps) {
  const activity = usePersonActivity(personRef, period);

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
          <CurrentWork work={activity.data.current_work} timeZone={activity.data.meta.timezone} />
          <ActivityRecords records={activity.data.records} timeZone={activity.data.meta.timezone} />
        </>
      ) : null}
    </div>
  );
}