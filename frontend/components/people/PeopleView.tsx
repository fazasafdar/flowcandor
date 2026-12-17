"use client";

import { useRouter } from "next/navigation";

import type { PeriodCode, PersonOption } from "../../lib/peopleTypes";
import { DEFAULT_PERIOD, periodLabel } from "../../lib/periods";
import { usePeople } from "../../lib/usePeople";
import { RECORDS_PANEL_ID } from "./ActivityRecords";
import { SampleDataBanner } from "../ui/SampleDataBanner";
import { EmptyMessage, ErrorState } from "../ui/States";
import { PersonActivity } from "./PersonActivity";

/** The web address for one person, period and records page, for example "/people/demo-qa-1?period=30d&page=2". */
export function personAddress(personRef: string, period: PeriodCode, page = 1): string {
  const pagePart = page > 1 ? `&page=${page}` : "";
  return `/people/${encodeURIComponent(personRef)}?period=${period}${pagePart}`;
}

interface PeopleViewProps {
  personRef?: string; // from the web address; empty means nobody is chosen
  period?: PeriodCode;
  page?: number; // the records page; 1 when the address has none
}

export function PeopleView({ personRef = "", period = DEFAULT_PERIOD, page = 1 }: PeopleViewProps) {
  const list = usePeople();
  const router = useRouter();

  function choosePerson(ref: string) {
    router.push(ref ? personAddress(ref, period) : "/people");
  }

  function choosePeriod(next: PeriodCode) {
    router.push(personAddress(personRef, next), { scroll: false });
  }

  function choosePage(next: number) {
    router.push(personAddress(personRef, period, next), { scroll: false });
    document.getElementById(`${RECORDS_PANEL_ID}-title`)?.scrollIntoView?.({ block: "start" });
  }

  const isListed = list.status === "ready" && list.data.people.some((person) => person.ref === personRef);

  return (
    <div className="people-page">
      {list.status === "ready" ? <SampleDataBanner source={list.data.meta.data_source} /> : null}

      <header className="people-page__header">
        <h1>People</h1>
        <p>Factual GitHub and Jira activity, one person at a time.</p>
      </header>

      {list.status === "loading" ? (
        <p role="status" aria-live="polite">
          Loading people…
        </p>
      ) : null}

      {list.status === "error" ? (
        <ErrorState title="The people list could not be loaded" message={list.error.message} onRetry={list.retry} />
      ) : null}

      {list.status === "ready" ? (
        <PersonPicker people={list.data.people} selectedRef={personRef} period={period} onSelect={choosePerson} />
      ) : null}

      {isListed ? (
        <PersonActivity
          key={personRef}
          personRef={personRef}
          period={period}
          page={page}
          onPeriodChange={choosePeriod}
          onPageChange={choosePage}
        />
      ) : null}
    </div>
  );
}

interface PersonPickerProps {
  people: PersonOption[];
  selectedRef: string;
  period: PeriodCode;
  onSelect: (ref: string) => void;
}

/** The CEO's person selector. Names appear in the backend's order (by name), never by activity. */
function PersonPicker({ people, selectedRef, period, onSelect }: PersonPickerProps) {
  if (people.length === 0) {
    return <EmptyMessage>No confirmed people yet. People appear here once an admin confirms them.</EmptyMessage>;
  }

  const selected = people.find((person) => person.ref === selectedRef);
  const notInList = selectedRef !== "" && !selected;

  return (
    <div className="people-picker">
      <label htmlFor="person-select" className="people-picker__label">
        Person
      </label>
      <select
        id="person-select"
        className="people-picker__select"
        value={selected ? selected.ref : ""}
        onChange={(event) => onSelect(event.target.value)}
      >
        <option value="">Choose a person</option>
        {people.map((person) => (
          <option key={person.ref} value={person.ref}>
            {person.display_name}
          </option>
        ))}
      </select>
      {selected ? (
        <p className="people-picker__status">{`Selected: ${selected.display_name} · ${periodLabel(period)}.`}</p>
      ) : null}
      {notInList ? (
        <EmptyMessage>This person can&apos;t be shown. Choose a person from the list.</EmptyMessage>
      ) : null}
    </div>
  );
}