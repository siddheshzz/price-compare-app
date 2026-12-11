export interface Variant { id: number; ram_gb: number | null; storage_gb: number; colour: string | null }
export interface Product { id: number; brand: string; model: string; variants: Variant[] }

/** One row of the comparison table: the store name links to product_url. */
export interface CompareRow {
  store: string; price: number | null; mrp: number | null; in_stock: boolean | null;
  seller: string | null; source: string; status: string; reason: string | null;
  product_url: string; observed_at: string; stale: boolean;
}

export interface StoreRow {
  id: number; name: string; acquisition_method: string | null;
  automation_works: boolean | null; last_success_at: string | null; last_error: string | null;
}

export interface ConsensusRow {
  store: string; store_id: number; consensus_price: number | null;
  observations: number; agreeing: number; confidence: string; status: string;
  last_reported_at: string | null; label: string;
}

export interface SubmissionRow {
  id: number; store_id: number; price: number; contributor: string | null;
  seller: string | null; product_url: string | null; in_stock: boolean;
  status: string; submitted_at: string;
}
