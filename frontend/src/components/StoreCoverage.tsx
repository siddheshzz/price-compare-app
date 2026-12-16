import { COVERAGE_LABELS } from "../lib/constants";
import type { CoverageRow } from "../types";
import { StoreIcon } from "./StoreIcon";

/** Stores without a price for this phone, each with the reason, so a missing
 * store is explained ("not found", "blocked") instead of silently absent. */
export function StoreCoverage({ rows }: { rows: CoverageRow[] }) {
  if (rows.length === 0) return null;
  return (
    <details className="coverage">
      <summary>
        Other stores ({rows.length})<span className="hint">why they have no price</span>
      </summary>
      <ul>
        {rows.map((r) => {
          const blocked = r.detail?.toLowerCase().includes("blocked");
          return (
            <li key={r.store}>
              <StoreIcon store={r.store} website={r.store_website} />
              <span className="coverage-store">{r.store}</span>
              <span className="coverage-reason">
                {COVERAGE_LABELS[r.reason] ?? r.reason}
                {blocked ? " — the store blocked our last check" : ""}
                {!blocked && r.detail?.startsWith("only wrong") ? " — only look-alikes found" : ""}
              </span>
            </li>
          );
        })}
      </ul>
    </details>
  );
}
