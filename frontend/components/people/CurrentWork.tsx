import { formatTimestamp } from "../../lib/dates";
import { formatCount, plural } from "../../lib/format";
import type { CurrentWorkSummary } from "../../lib/peopleTypes";
import { Panel } from "../ui/Panel";
import { EmptyMessage } from "../ui/States";
import { StatusPill } from "../ui/StatusPill";

interface CurrentWorkProps {
  work: CurrentWorkSummary;
  timeZone: string;
}

/**
 * The person's open tickets at the last sync, most urgent first (the backend's order).
 * A snapshot, not a period count: it stays the same whichever period is chosen.
 */
export function CurrentWork({ work, timeZone }: CurrentWorkProps) {
  const subtitle =
    `As of the last sync, ${formatTimestamp(work.as_of, timeZone)} · ` +
    `${plural(work.outstanding_tickets, "open ticket")} · ${formatCount(work.work_in_progress)} in progress`;

  return (
    <Panel id="current-work" title="Current work" subtitle={subtitle}>
      {work.open_tickets.length === 0 ? (
        <EmptyMessage>No open tickets were assigned to this person at the last sync.</EmptyMessage>
      ) : (
        <div className="table-scroll">
          <table className="people-table">
            <thead>
              <tr>
                <th scope="col">Ticket</th>
                <th scope="col">Title</th>
                <th scope="col">Project</th>
                <th scope="col">Status</th>
                <th scope="col">In this status since</th>
              </tr>
            </thead>
            <tbody>
              {work.open_tickets.map((ticket) => (
                <tr key={ticket.key}>
                  <td className="people-table__key">{ticket.key}</td>
                  <td>{ticket.title}</td>
                  <td>{ticket.project_key}</td>
                  <td>
                    <StatusPill status={ticket.status} label={ticket.status_label} />
                  </td>
                  <td>{ticket.in_status_since ? formatTimestamp(ticket.in_status_since, timeZone) : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}