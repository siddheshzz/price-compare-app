import { sourceLabel } from "../lib/format";

/** Acquisition-method label: API / Browser / Community / HTML / Test data. */
export function SourceBadge({ source }: { source: string }) {
  return <span className={`src src-${source}`}>{sourceLabel(source)}</span>;
}
