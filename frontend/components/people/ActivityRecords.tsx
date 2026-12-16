import { formatTimestamp } from "../../lib/dates";
import { formatCount } from "../../lib/format";
import type { RecordsPage } from "../../lib/peopleTypes";
import { RECORD_KIND_LABELS, SOURCE_LABELS } from "../../lib/recordLabels";
import { Panel } from "../ui/Panel";
import { EmptyMessage } from "../ui/States";

interface ActivityRecordsProps {
  records: RecordsPage;
  timeZone: string;
}

/** The evidence behind the numbers: this person's activity records, newest first, one page at a time. */
export function ActivityRecords({ records, timeZone }: ActivityRecordsProps) {
  const subtitle = `${formatCount(records.total_records)} records in this period · newest first · times in ${timeZone}`;

  return (
    <Panel id="activity-records" title="Activity records" subtitle={subtitle}>
      {records.total_records === 0 ? (
        <EmptyMessage>No activity records for this person in this period.</EmptyMessage>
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
          <p className="records-footer">{pageSummary(records)}</p>
        </>
      )}
    </Panel>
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