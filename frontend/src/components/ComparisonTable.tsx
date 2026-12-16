import { useState } from "react";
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
  const [open, setOpen] = useState<Set<string>>(new Set());
  const toggle = (key: string) => setOpen((cur) => {
    const next = new Set(cur);
    if (next.has(key)) next.delete(key); else next.add(key);
    return next;
  });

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
          const rowKey = `row-${r.store.replace(/\W+/g, "-")}-${i}`;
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
                <button type="button" className="info-btn" aria-expanded={open.has(rowKey)}
                        aria-controls={`${rowKey}-info`} onClick={() => toggle(rowKey)}
                        aria-label={`Details for ${r.store}`}>
                  {open.has(rowKey) ? "Hide" : "Details"}
                </button>
                {open.has(rowKey) && (
                  <span id={`${rowKey}-info`}>
                    <span className="checked">
                      Checked {timeAgo(r.observed_at)}
                      {r.seller ? ` · sold by ${r.seller}` : ""}
                      {r.colour ? ` · ${r.colour}` : ""}
                    </span>
                    {detail && <span className="row-detail">{detail}</span>}
                  </span>
                )}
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
