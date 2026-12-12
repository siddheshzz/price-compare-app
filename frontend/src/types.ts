export interface Variant { id: number; ram_gb: number | null; storage_gb: number; colour: string | null }
export interface Product { id: number; brand: string; model: string; variants: Variant[] }

/** One row of the comparison table: the store name links to product_url. */
export interface CompareRow {
  store: string; price: number | null; mrp: number | null; in_stock: boolean | null;
  seller: string | null; source: string; status: string; reason: string | null;
  product_url: string; observed_at: string; stale: boolean;
}
