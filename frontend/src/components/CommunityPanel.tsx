import { useState } from "react";
import { submitCommunity } from "../api/community";
import { useCommunity } from "../hooks/useCommunity";
import { COMMUNITY_LABEL, ConsensusOutcome } from "../lib/constants";
import { fmtTime, inr } from "../lib/format";
import type { StoreRow } from "../types";

interface Props {
  variantId: number | null;
  productLabel: string;
  stores: StoreRow[];
}

/** Consensus Hybrid UI: consensus table + submission form + recent submissions. */
export function CommunityPanel({ variantId, productLabel, stores }: Props) {
  const { consensus, subs, reload } = useCommunity(variantId, variantId != null);
  const [notice, setNotice] = useState<string | null>(null);
  const [storeId, setStoreId] = useState("");
  const [price, setPrice] = useState("");
  const [who, setWho] = useState("");
  const [url, setUrl] = useState("");
  const [seller, setSeller] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (variantId == null || !storeId || !price) return;
    try {
      const res = await submitCommunity({
        variant_id: variantId, store_id: Number(storeId), price: Number(price),
        contributor: who || "anonymous", product_url: url || null,
        seller: seller || null, in_stock: true,
      });
      setNotice(`Community submission: ${res.status}${res.reason ? ` — ${res.reason}` : ""}` +
        ` (${COMMUNITY_LABEL.toLowerCase()}, not retailer-verified)`);
      await reload();
    } catch (err) {
      setNotice(`Submission failed: ${err}`);
    }
  }

  return (
    <>
      <p className="variant-line">Consensus Hybrid for: {productLabel} (pick the variant on the
        Compare tab). {COMMUNITY_LABEL} — <b>not retailer-verified</b>.</p>
      {notice && <p className="notice">{notice}</p>}
      <table>
        <thead><tr><th>Store</th><th>Consensus price</th><th>Observations</th>
          <th>Confidence</th><th>Status</th><th>Last reported</th></tr></thead>
        <tbody>
          {consensus.map((c) => (
            <tr key={c.store_id}><td>{c.store}</td><td className="price">{inr(c.consensus_price)}</td>
              <td>{c.agreeing} of {c.observations} agree</td><td>{c.confidence}</td>
              <td>{c.status === ConsensusOutcome.DISPUTED ? <span className="flag">⚑ disputed</span> : c.status}</td>
              <td>{fmtTime(c.last_reported_at)}</td></tr>
          ))}
          {consensus.length === 0 &&
            <tr><td colSpan={6}>No community observations yet — be the first below.</td></tr>}
        </tbody>
      </table>

      <h2>Submit an observation</h2>
      <form className="filters" onSubmit={onSubmit}>
        <label>Store<select required value={storeId} onChange={(e) => setStoreId(e.target.value)}>
          <option value="">Select store</option>
          {stores.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
        <label>Observed price (₹)<input required inputMode="numeric" value={price}
          onChange={(e) => setPrice(e.target.value)} placeholder="74999" /></label>
        <label>Your handle<input value={who} onChange={(e) => setWho(e.target.value)}
          placeholder="one vote per handle" /></label>
        <label>Product URL<input value={url} onChange={(e) => setUrl(e.target.value)}
          placeholder="https://…" /></label>
        <label>Seller<input value={seller} onChange={(e) => setSeller(e.target.value)} /></label>
        <button type="submit" disabled={variantId == null}>Submit</button>
      </form>

      <h2>Recent submissions</h2>
      <table>
        <thead><tr><th>Contributor</th><th>Price</th><th>Store</th><th>Status</th><th>Submitted</th></tr></thead>
        <tbody>
          {subs.map((s) => (
            <tr key={s.id}><td>{s.contributor}</td><td>{inr(s.price)}</td>
              <td>{stores.find((x) => x.id === s.store_id)?.name ?? s.store_id}</td>
              <td>{s.status}</td><td>{fmtTime(s.submitted_at)}</td></tr>
          ))}
          {subs.length === 0 && <tr><td colSpan={5}>None yet.</td></tr>}
        </tbody>
      </table>
    </>
  );
}
