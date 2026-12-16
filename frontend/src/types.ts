export interface Variant { id: number; ram_gb: number | null; storage_gb: number; colour: string | null }
export interface Product {
  id: number; brand: string; model: string; variants: Variant[];
  category?: string | null;
  /** queued | running | done | failed; null = never searched by the discovery job */
  discovery_state?: string | null;
  discovery_note?: string | null;
}

/** One row of the comparison table: the store name links to product_url. */
export interface HistoryPoint {
  observed_at: string; price: number | null; mrp: number | null;
  in_stock: boolean | null; seller: string | null; source: string; status: string;
}

export interface HistorySeries {
  store: string; store_website?: string | null; colour: string | null; product_url: string;
  points: HistoryPoint[];
}

export interface CompareRow {
  store: string; store_website?: string | null; store_check_failed?: boolean; price: number | null; mrp: number | null; in_stock: boolean | null;
  seller: string | null; colour: string | null; source: string; status: string; reason: string | null;
  product_url: string; observed_at: string; stale: boolean;
}

/** A store with no price row for the selected variant, and why. */
export interface CoverageRow {
  store: string; store_website: string | null; reason: string; detail: string | null;
}

export interface AdminProduct {
  id: number; brand: string; model: string; category: string | null; source: string | null;
  discovery_state: string | null; discovery_note: string | null;
  discovery_updated_at: string | null;
  variants: { id: number; storage_gb: number; ram_gb: number | null }[];
  listings: { live: number; pending_review: number; rejected: number };
}

export interface AdminListing {
  id: number; store: string | null; store_website: string | null; variant_id: number;
  brand: string | null; model: string | null; storage_gb: number | null; ram_gb: number | null;
  title: string | null; product_url: string; colour: string | null;
  match_status: string | null; match_score: number | null; match_reasons: string | null;
  price: number | null; reading_status: string | null; observed_at: string | null;
}

export interface NewProduct {
  brand: string; model: string; variants: { storage_gb: number; ram_gb: number | null }[];
}

/** Response of POST /requests ("add this phone"). */
export interface RequestResult {
  status: string; // recorded | already_requested | added | exists
  brand: string; model: string; ram_gb: number | null; storage_gb: number | null;
  count: number; threshold: number; product_id?: number;
}

export interface RequestSummary {
  brand: string; model: string; people: number; threshold: number;
  sizes: { storage_gb: number; ram_gb: number | null }[];
  product_id: number | null; last_requested_at: string;
}
