import { formatRange } from "../../lib/dates";
import { plural } from "../../lib/format";
import type { AppliedRange } from "../../lib/types";
import { Note } from "../ui/States";

/**
 * The exact dates behind the numbers on screen, as the backend worked them out.
 * The frontend only formats them: it never calculates a period's dates itself.
 */
export function PeriodWindow({ range }: { range: AppliedRange }) {
  return (
    <div className="period-window">
      <p className="period-window__dates">
        <strong>{`${formatRange(range)} · ${plural(range.days, "day")}`}</strong>
      </p>
      {range.notes.map((note) => (
        <Note key={note}>{note}</Note>
      ))}
    </div>
  );
}