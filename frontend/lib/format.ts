const integer = new Intl.NumberFormat("en-GB");

export function formatCount(value: number): string {
  return integer.format(value);
}

export function plural(count: number, singular: string, pluralForm = `${singular}s`): string {
  return `${formatCount(count)} ${count === 1 ? singular : pluralForm}`;
}

export function formatHours(hours: number | null): string {
  if (hours === null) return "—";
  if (hours < 48) return `${hours.toFixed(1)} h`;
  return `${(hours / 24).toFixed(1)} days`;
}

export function formatDays(days: number | null): string {
  if (days === null) return "—";
  return `${days.toFixed(1)} days`;
}

export function formatAge(days: number): string {
  return days < 1 ? "< 1 day" : plural(days, "day");
}
