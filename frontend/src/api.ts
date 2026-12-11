const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export interface Variant { id: number; ram_gb: number | null; storage_gb: number; colour: string | null }
export interface Product { id: number; brand: string; model: string; variants: Variant[] }
export interface CompareRow {
  store: string; price: number | null; mrp: number | null; in_stock: boolean | null;
  seller: string | null; source: string; status: string; reason: string | null;
  product_url: string; observed_at: string; stale: boolean;
}
export interface StoreRow {
  id: number; name: string; acquisition_method: string | null;
  automation_works: boolean | null; last_success_at: string | null; last_error: string | null;
}

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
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

export const api = {
  consensus: (variantId: number) => get<ConsensusRow[]>(`/community/consensus?variant_id=${variantId}`),
  submissions: (variantId: number) => get<SubmissionRow[]>(`/community/submissions?variant_id=${variantId}`),
  submitCommunity: (body: Record<string, unknown>) =>
    fetch(`${BASE}/community/submissions`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(async (r) => ({ status: r.status, body: await r.json() })),
  catalogue: () => get<Product[]>("/catalogue"),
  stores: () => get<StoreRow[]>("/stores"),
  compare: (variantId: number) => get<CompareRow[]>(`/compare?variant_id=${variantId}`),
  discoverAmazon: (query: string) =>
    fetch(`${BASE}/discover/amazon`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    }).then((r) => r.json()),
};

export const inr = (n: number | null) => (n == null ? "—" : "₹" + n.toLocaleString("en-IN"));

export function sourceLabel(source: string): string {
  return { public_api: "API", browser: "Browser", community: "Community",
           html: "HTML", manual_test: "Test data" }[source] ?? source;
}
