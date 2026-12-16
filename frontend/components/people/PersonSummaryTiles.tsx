import { formatCount } from "../../lib/format";
import type { PersonSummary } from "../../lib/peopleTypes";

interface TileGroup {
  title: string;
  tiles: { label: string; value: number }[];
}

/** The period's numbers for one person, in the two approved groups. Plain facts: no colours, no judgments. */
export function PersonSummaryTiles({ summary }: { summary: PersonSummary }) {
  const groups: TileGroup[] = [
    {
      title: "Code · GitHub",
      tiles: [
        { label: "Commits", value: summary.commits },
        { label: "Pushes", value: summary.pushes },
        { label: "PRs opened", value: summary.prs_opened },
        { label: "Own PRs merged", value: summary.prs_merged_as_author },
        { label: "Merged for others", value: summary.prs_merged_for_others },
        { label: "Reviews given", value: summary.reviews_submitted },
      ],
    },
    {
      title: "Tickets · Jira",
      tiles: [
        { label: "Tickets created", value: summary.tickets_created },
        { label: "Tickets completed", value: summary.tickets_completed },
        { label: "Tickets updated", value: summary.tickets_updated },
        { label: "Moves into or out of QA", value: summary.qa_actions },
      ],
    },
  ];

  return (
    <section className="person-summary" aria-label="Activity summary">
      {groups.map((group) => (
        <div key={group.title} className="person-summary__group">
          <h2 className="person-summary__title">{group.title}</h2>
          <div className="tiles">
            {group.tiles.map((tile) => (
              <div key={tile.label} className="tile">
                <p className="tile__label">{tile.label}</p>
                <p className="tile__value">{formatCount(tile.value)}</p>
              </div>
            ))}
          </div>
        </div>
      ))}
      <p className="person-summary__note">Every number is counted from this person&apos;s activity records.</p>
    </section>
  );
}