import { formatTimestamp } from "../../lib/dates";
import { formatCount, plural } from "../../lib/format";
import type { RecordsPage } from "../../lib/peopleTypes";
import { RECORD_KIND_LABELS, SOURCE_LABELS } from "../../lib/recordLabels";
import { Panel } from "../ui/Panel";
import { EmptyMessage } from "../ui/States";

/** The records panel's id. Its heading's id is `${RECORDS_PANEL_ID}-title`, which the page scrolls to. */
export const RECORDS_PANEL_ID = "activity-records";

interface ActivityRecordsProps {
  records: RecordsPage;
  timeZone: string;
  onPageChange: (page: number) => void;
}

/** The evidence behind the numbers: this person's activity records, newest first, one page at a time. */
export function ActivityRecords({ records, timeZone, onPageChange }: ActivityRecordsProps) {
  const subtitle = `${formatCount(records.total_records)} records in this period · newest first · times in ${timeZone}`;

  return (
    <Panel id={RECORDS_PANEL_ID} title="Activity records" subtitle={subtitle}>
      {records.total_records === 0 ? (
        <EmptyMessage>No activity records for this person in this period.</EmptyMessage>
      ) : records.items.length === 0 ? (
        <PastLastPage records={records} onPageChange={onPageChange} />
      ) : (
        <>
          <div className="table-scroll">
            <table className="people-table people-table--wide">
              <thead>
                <tr>
                  <th scope="col">When</th>
                  <th scope="col">Source</th>
                  <th scope="col">What happened</th>
                  <th scope="col">Reference</th>
                  <th scope="col">Title</th>
                  <th scope="col">Status</th>
                  <th scope="col">Their part</th>
                </tr>
              </thead>
              <tbody>
                {records.items.map((record, index) => (
                  <tr key={`${record.occurred_at}-${record.kind}-${record.reference}-${index}`}>
                    <td className="people-table__nowrap">{formatTimestamp(record.occurred_at, timeZone)}</td>
                    <td>{SOURCE_LABELS[record.source]}</td>
                    <td>{RECORD_KIND_LABELS[record.kind]}</td>
                    <td className="people-table__key">{record.reference}</td>
                    <td>{record.title}</td>
                    <td>{record.status ?? ""}</td>
                    <td>{record.person_part}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="records-footer">
            <p className="records-footer__summary">{pageSummary(records)}</p>
            <div className="records-footer__buttons">
              <button
                type="button"
                className="button"
                disabled={records.page <= 1}
                onClick={() => onPageChange(records.page - 1)}
              >
                Previous
              </button>
              <button
                type="button"
                className="button"
                disabled={records.page >= records.total_pages}
                onClick={() => onPageChange(records.page + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </Panel>
  );
}

/** A page number past the last page, for example typed into the address. */
function PastLastPage({ records, onPageChange }: { records: RecordsPage; onPageChange: (page: number) => void }) {
  return (
    <div className="records-past-end">
      <EmptyMessage>
        {`There is no page ${records.page}. This period has ${plural(records.total_pages, "page")} of records.`}
      </EmptyMessage>
      <button type="button" className="button" onClick={() => onPageChange(1)}>
        Go to page 1
      </button>
    </div>
  );
}

/** For example "Showing 1–50 of 319 · page 1 of 7". Uses only numbers the backend sent. */
function pageSummary(records: RecordsPage): string {
  const first = (records.page - 1) * records.page_size + 1;
  const last = first + records.items.length - 1;
  return (
    `Showing ${formatCount(first)}–${formatCount(last)} of ${formatCount(records.total_records)} · ` +
    `page ${records.page} of ${records.total_pages}`
  );
}