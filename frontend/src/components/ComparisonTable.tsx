import { ReadingStatus } from "../lib/constants";
import { inr } from "../lib/format";
import type { CompareRow } from "../types";
import { StoreIcon } from "./StoreIcon";

/**
 * Clean two-column comparison: store name (click → the retailer's listing)
 * and price. Valid prices first, lowest on top and highlighted; anything
 * flagged / unavailable / out of stock sinks below with a short note.
 */
export function ComparisonTable({ rows }: { rows: CompareRow[] }) {
  const sorted = [...rows].sort((a, b) => {
    const rank = (r: CompareRow) => (r.status === ReadingStatus.ACCEPTED ? 0 : 1);
    return rank(a) - rank(b) || (a.price ?? Infinity) - (b.price ?? Infinity);
  });
  const lowestAccepted = sorted.find((r) => r.status === ReadingStatus.ACCEPTED && r.price != null);

  return (
    <table>
      <thead>
        <tr><th>Store</th><th className="price-col">Price</th></tr>
      </thead>
      <tbody>
        {sorted.map((r, i) => {
          const isLowest = r === lowestAccepted;
          const note =
            r.status === ReadingStatus.OUT_OF_STOCK ? "Out of stock"
            : r.status === ReadingStatus.UNAVAILABLE ? (r.reason ?? "Unavailable")
            : r.status === ReadingStatus.FLAGGED ? "Flagged — not confirmed"
            : r.status === ReadingStatus.REJECTED ? "Rejected"
            : r.stale ? "Stale" : null;
          return (
            <tr key={`${r.store}-${i}`} className={isLowest ? "lowest" : ""}>
              <td>
                <StoreIcon store={r.store} website={r.store_website} />
                {r.product_url ? (
                  <a className="store-link" href={r.product_url} target="_blank"
                     rel="noopener noreferrer" title={`Open this ${r.store} listing`}>
                    {r.store} <span aria-hidden="true">↗</span>
                  </a>
                ) : r.store}
                {isLowest && <span className="lowest-badge">Lowest</span>}
              </td>
              <td className="price-col">
                <span className="price">{inr(r.price)}</span>
                {note && <span className="note">{note}</span>}
              </td>
            </tr>
          );
        })}
        {sorted.length === 0 && (
          <tr><td colSpan={2} className="empty">No prices yet for this phone.</td></tr>
        )}
      </tbody>
    </table>
  );
}
