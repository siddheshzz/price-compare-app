import { ListingMatch } from "../lib/constants";
import { inr, productName, storageLabel } from "../lib/format";
import type { AdminListing } from "../types";
import { StoreIcon } from "./StoreIcon";

const STATUS_LABEL: Record<string, string> = {
  [ListingMatch.AUTO_APPROVED]: "Live (auto)",
  [ListingMatch.APPROVED]: "Live (approved)",
  [ListingMatch.PENDING_REVIEW]: "Needs review",
  [ListingMatch.REJECTED]: "Rejected",
};

interface Props {
  listings: AdminListing[];
  busyId: number | null;
  onApprove: (id: number) => void;
  onReject: (id: number) => void;
  empty: string;
}

/** Store listings with the match evidence and approve/reject actions. */
export function ListingList({ listings, busyId, onApprove, onReject, empty }: Props) {
  if (listings.length === 0) return <p className="empty">{empty}</p>;
  return (
    <ul className="listing-list">
      {listings.map((l) => {
        const status = l.match_status ?? ListingMatch.APPROVED;
        return (
          <li key={l.id} className="listing-card">
            <div className="listing-head">
              <StoreIcon store={l.store ?? "?"} website={l.store_website} />
              <strong>{l.store}</strong>
              <span className={`pill pill-${status}`}>{STATUS_LABEL[status] ?? status}</span>
              {l.match_score != null && <span className="score">match {l.match_score}/100</span>}
              <span className="listing-price">{inr(l.price)}</span>
            </div>
            <p className="listing-for">
              For: {l.brand && l.model ? productName(l.brand, l.model) : l.model}
              {l.storage_gb != null ? ` · ${storageLabel(l.storage_gb)}` : ""}
              {l.ram_gb != null ? ` · ${l.ram_gb} GB RAM` : ""}
            </p>
            <p className="listing-title">
              Store says: <a href={l.product_url} target="_blank" rel="noopener noreferrer">
                {l.title || l.product_url} <span aria-hidden="true">↗</span>
              </a>
            </p>
            {l.match_reasons && <p className="listing-reasons">{l.match_reasons}</p>}
            <div className="listing-actions">
              {status !== ListingMatch.APPROVED && (
                <button type="button" className="btn" disabled={busyId === l.id}
                        onClick={() => onApprove(l.id)}>
                  Right product
                </button>
              )}
              {status !== ListingMatch.REJECTED && (
                <button type="button" className="btn btn-danger" disabled={busyId === l.id}
                        onClick={() => onReject(l.id)}>
                  Wrong product
                </button>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
