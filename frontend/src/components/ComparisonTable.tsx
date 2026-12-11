import { ReadingStatus } from "../lib/constants";
import { fmtTime, inr } from "../lib/format";
import type { CompareRow } from "../types";
import { SourceBadge } from "./SourceBadge";

/**
 * The store/source name IS the link: clicking it opens that exact retailer
 * listing (product_url) in a new tab so the user can verify the price.
 */
function StoreLink({ row }: { row: CompareRow }) {
  if (!row.product_url) return <>{row.store}</>;
  return (
    <a className="store-link" href={row.product_url} target="_blank"
       rel="noopener noreferrer"
       title={`Open this ${row.store} listing in a new tab`}>
      {row.store} <span aria-hidden="true">↗</span>
    </a>
  );
}

export function ComparisonTable({ rows }: { rows: CompareRow[] }) {
  return (
    <table>
      <thead><tr><th>Store</th><th>Price</th><th>MRP</th><th>Availability</th>
        <th>Last checked</th><th>Source</th><th>Seller</th></tr></thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className={r.status !== ReadingStatus.ACCEPTED ? "dim" : ""}>
            <td><StoreLink row={r} /></td>
            <td className="price">{inr(r.price)}{r.mrp && r.price
              ? <span className="off"> ({Math.round((1 - r.price / r.mrp) * 100)}% off)</span> : ""}</td>
            <td>{inr(r.mrp)}</td>
            <td>{r.status === ReadingStatus.OUT_OF_STOCK ? "Out of stock"
                : r.status === ReadingStatus.UNAVAILABLE ? `Unavailable${r.reason ? `: ${r.reason}` : ""}`
                : r.in_stock ? "In stock" : "Unknown"}
              {r.status === ReadingStatus.FLAGGED &&
                <span className="flag" title={r.reason ?? ""}> ⚑ flagged{r.reason ? `: ${r.reason}` : ""}</span>}
              {r.stale && <span className="stale"> stale (&gt;12h)</span>}</td>
            <td>{fmtTime(r.observed_at)}</td>
            <td><SourceBadge source={r.source} /></td>
            <td>{r.seller ?? "—"}</td>
          </tr>
        ))}
        {rows.length === 0 &&
          <tr><td colSpan={7}>No readings yet for this variant (older than 48h are hidden). Run discovery above.</td></tr>}
      </tbody>
    </table>
  );
}
