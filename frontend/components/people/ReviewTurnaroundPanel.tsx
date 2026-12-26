import { formatCount, formatHours, plural } from "../../lib/format";
import type { MedianFigure, ReviewTurnaround } from "../../lib/peopleTypes";

/**
 * The two review turnaround figures and the still-waiting snapshot. Facts only: no colours, no
 * "good" or "slow" labels, no comparison with anyone else.
 */
export function ReviewTurnaroundPanel({ figures }: { figures: ReviewTurnaround }) {
  const waiting = figures.still_waiting;

  return (
    <section className="person-summary" aria-label="Review turnaround">
      <h2 className="person-summary__title">Review turnaround · GitHub</h2>
      <div className="tiles">
        <MedianTile label="Waiting time for review on their PRs" figure={figures.waiting_for_review} unit="PR" />
        <MedianTile label="Time to give a review when asked" figure={figures.giving_reviews} unit="request" />
        <div className="tile">
          <p className="tile__label">Still waiting for a first review</p>
          <p className="tile__value">{formatCount(waiting.count)}</p>
          <p className="tile__detail">
            {waiting.oldest_wait_hours === null
              ? "As of the last sync"
              : `Oldest: ${formatHours(waiting.oldest_wait_hours)} · as of the last sync`}
          </p>
        </div>
      </div>
      <p className="person-summary__note">
        Medians, so one unusual PR does not distort a figure. Draft PRs are not counted.
      </p>
    </section>
  );
}

function MedianTile({ label, figure, unit }: { label: string; figure: MedianFigure; unit: string }) {
  return (
    <div className="tile">
      <p className="tile__label">{label}</p>
      {figure.median_hours === null ? (
        <p className="tile__value tile__value--none">No data for this period</p>
      ) : (
        <>
          <p className="tile__value">{formatHours(figure.median_hours)}</p>
          <p className="tile__detail">{`Median, from ${plural(figure.count, unit)}`}</p>
        </>
      )}
    </div>
  );
}