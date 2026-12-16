import { ReadingStatus } from "../lib/constants";
import { inr, timeAgo } from "../lib/format";
import { explainRow } from "../lib/statusText";
import type { CompareRow } from "../types";
import { StoreIcon } from "./StoreIcon";

/**
 * Store (click → the retailer's listing) and price. Confirmed prices first,
 * lowest on top and highlighted; anything not confirmed / out of stock sinks
 * below with a plain-language reason. Every row says when it was checked.
 */
export function ComparisonTable({ rows, emptyText }: { rows: CompareRow[]; emptyText: string }) {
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
          const { label, detail } = explainRow(r);
          const confirmed = r.status === ReadingStatus.ACCEPTED;
          return (
            <tr key={`${r.store}-${i}`} className={isLowest ? "lowest" : confirmed ? "" : "unconfirmed"}>
              <td>
                <StoreIcon store={r.store} website={r.store_website} />
                {r.product_url ? (
                  <a className="store-link" href={r.product_url} target="_blank"
                     rel="noopener noreferrer" title={`Open this ${r.store} listing`}>
                    {r.store} <span aria-hidden="true">↗</span>
                  </a>
                ) : r.store}
                {isLowest && <span className="lowest-badge">Lowest</span>}
                <span className="checked">Checked {timeAgo(r.observed_at)}</span>
                {detail && <span className="row-detail">{detail}</span>}
              </td>
              <td className="price-col">
                <span className={confirmed ? "price" : "price muted"}>
                  {r.price == null ? "—" : inr(r.price)}
                </span>
                {label && <span className={`tag tag-${r.status}${r.stale ? " tag-stale" : ""}`}>{label}</span>}
              </td>
            </tr>
          );
        })}
        {sorted.length === 0 && (
          <tr><td colSpan={2} className="empty">{emptyText}</td></tr>
        )}
      </tbody>
    </table>
  );
}
