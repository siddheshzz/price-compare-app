import { useEffect, useMemo, useState } from "react";
import { api, inr, sourceLabel, type Product, type CompareRow, type StoreRow, type ConsensusRow, type SubmissionRow } from "./api";

type Page = "compare" | "community" | "stores";

function fmtTime(iso: string | null) {
  if (!iso) return "never";
  const d = new Date(iso.includes("Z") || iso.includes("+") ? iso : iso + "Z");
  return d.toLocaleString("en-IN", { hour12: false });
}

export default function App() {
  const [page, setPage] = useState<Page>("compare");
  const [catalogue, setCatalogue] = useState<Product[]>([]);
  const [rows, setRows] = useState<CompareRow[]>([]);
  const [stores, setStores] = useState<StoreRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [storage, setStorage] = useState("");
  const [colour, setColour] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [consensus, setConsensus] = useState<ConsensusRow[]>([]);
  const [subs, setSubs] = useState<SubmissionRow[]>([]);
  const [cStore, setCStore] = useState("");
  const [cPrice, setCPrice] = useState("");
  const [cWho, setCWho] = useState("");
  const [cUrl, setCUrl] = useState("");
  const [cSeller, setCSeller] = useState("");

  useEffect(() => {
    api.catalogue().then((cat) => {
      setCatalogue(cat);
      const s25 = cat.find((p) => p.model === "Galaxy S25") ?? cat[0];
      if (s25) {
        setBrand(s25.brand); setModel(s25.model);
        const v256 = s25.variants.find((v) => v.storage_gb === 256) ?? s25.variants[0];
        if (v256) setStorage(String(v256.storage_gb));
      }
    }).catch((e) => setError(`Backend unreachable (${e}). Start it: cd backend && uvicorn app.main:app --port 8000`));
    api.stores().then(setStores).catch(() => {});
  }, []);

  const models = useMemo(() => catalogue.filter((p) => !brand || p.brand === brand), [catalogue, brand]);
  const product = catalogue.find((p) => p.model === model);
  const variant = product?.variants.find(
    (v) => String(v.storage_gb) === storage && (v.colour ?? "") === colour);

  useEffect(() => {
    if (!variant) { setRows([]); return; }
    setError(null);
    api.compare(variant.id).then(setRows)
      .catch((e) => setError(String(e)));
  }, [variant?.id]);

  useEffect(() => {
    if (!variant || page !== "community") return;
    api.consensus(variant.id).then(setConsensus).catch(() => {});
    api.submissions(variant.id).then(setSubs).catch(() => {});
  }, [variant?.id, page]);

  async function submitCommunity(e: React.FormEvent) {
    e.preventDefault();
    if (!variant || !cStore || !cPrice) return;
    const res = await api.submitCommunity({
      variant_id: variant.id, store_id: Number(cStore), price: Number(cPrice),
      contributor: cWho || "anonymous", product_url: cUrl || null,
      seller: cSeller || null, in_stock: true,
    });
    setNotice(`Community submission: ${res.body.status ?? res.body.detail ?? res.status}` +
      " (community-reported, not retailer-verified)");
    setConsensus(await api.consensus(variant.id));
    setSubs(await api.submissions(variant.id));
  }

  async function runDiscovery() {
    if (!product || !storage) return;
    setBusy(true); setNotice(null);
    try {
      const res = await api.discoverAmazon(`${product.brand} ${product.model} ${storage}GB`);
      setNotice(`Amazon discovery: ${res.saved ?? 0} saved, ${res.candidates ?? 0} candidates` +
        (res.blocked ? ` — blocked: ${res.blocked}` : ""));
      if (variant) setRows(await api.compare(variant.id));
    } catch (e) { setNotice(`Discovery failed: ${e}`); }
    setBusy(false);
  }

  const colours = useMemo(
    () => Array.from(new Set((product?.variants ?? []).map((v) => v.colour ?? ""))), [product]);

  return (
    <div className="app">
      <header>
        <h1>Smartphone Price Comparison <span className="poc">POC · India</span></h1>
        <nav>
          <button className={page === "compare" ? "active" : ""} onClick={() => setPage("compare")}>Compare</button>
          <button className={page === "community" ? "active" : ""} onClick={() => setPage("community")}>Community</button>
          <button className={page === "stores" ? "active" : ""} onClick={() => setPage("stores")}>Store status</button>
        </nav>
      </header>
      {error && <p className="error">{error}</p>}

      {page === "compare" ? (
        <>
          <section className="filters">
            <label>Brand
              <select value={brand} onChange={(e) => { setBrand(e.target.value); setModel(""); setStorage(""); }}>
                <option value="">All</option>
                {Array.from(new Set(catalogue.map((p) => p.brand))).map((b) => <option key={b}>{b}</option>)}
              </select></label>
            <label>Model
              <select value={model} onChange={(e) => { setModel(e.target.value); setStorage(""); }}>
                <option value="">Select model</option>
                {models.map((p) => <option key={p.id} value={p.model}>{p.model}</option>)}
              </select></label>
            <label>Storage
              <select value={storage} onChange={(e) => setStorage(e.target.value)}>
                <option value="">Select storage</option>
                {(product?.variants ?? []).map((v) => (
                  <option key={v.id} value={v.storage_gb}>{v.storage_gb >= 1024 ? `${v.storage_gb / 1024} TB` : `${v.storage_gb} GB`}</option>))}
              </select></label>
            <label>Colour
              <select value={colour} onChange={(e) => setColour(e.target.value)}>
                <option value="">Any (unverified)</option>
                {colours.filter(Boolean).map((c) => <option key={c} value={c}>{c}</option>)}
              </select></label>
            <button onClick={runDiscovery} disabled={busy || !variant}>
              {busy ? "Checking Amazon…" : "Run Amazon discovery"}
            </button>
          </section>
          {notice && <p className="notice">{notice}</p>}
          {variant && <p className="variant-line">Variant #{variant.id} — {product?.brand} {product?.model},
            {variant.storage_gb} GB{variant.ram_gb ? ` · ${variant.ram_gb} GB RAM` : " · RAM unverified"}
            {variant.colour ? ` · ${variant.colour}` : " · colour unverified"}. Sorted by lowest valid price; flagged readings are never shown as confirmed.</p>}

          <table>
            <thead><tr><th>Store</th><th>Price</th><th>MRP</th><th>Availability</th>
              <th>Last checked</th><th>Source</th><th>Seller / link</th></tr></thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i} className={r.status !== "accepted" ? "dim" : ""}>
                  <td>{r.store}</td>
                  <td className="price">{inr(r.price)}{r.mrp && r.price ? <span className="off"> ({Math.round((1 - r.price / r.mrp) * 100)}% off)</span> : ""}</td>
                  <td>{inr(r.mrp)}</td>
                  <td>{r.status === "out_of_stock" ? "Out of stock"
                      : r.status === "unavailable" ? `Unavailable${r.reason ? `: ${r.reason}` : ""}`
                      : r.in_stock ? "In stock" : "Unknown"}
                    {r.status === "flagged" && <span className="flag" title={r.reason ?? ""}> ⚑ flagged{r.reason ? `: ${r.reason}` : ""}</span>}
                    {r.stale && <span className="stale"> stale (&gt;12h)</span>}</td>
                  <td>{fmtTime(r.observed_at)}</td>
                  <td><span className={`src src-${r.source}`}>{sourceLabel(r.source)}</span></td>
                  <td>{r.seller ?? "—"}{" "}
                    <a href={r.product_url} target="_blank" rel="noreferrer">retailer ↗</a></td>
                </tr>
              ))}
              {rows.length === 0 && <tr><td colSpan={7}>No readings yet for this variant (older than 48h are hidden). Run discovery above.</td></tr>}
            </tbody>
          </table>
        </>
      ) : page === "community" ? (
        <>
          <p className="variant-line">Consensus Hybrid for: {product?.brand} {product?.model}
            {variant ? ` · ${variant.storage_gb} GB` : ""} (pick the variant on the Compare tab).
            Community-reported — <b>not retailer-verified</b>.</p>
          {notice && <p className="notice">{notice}</p>}
          <table>
            <thead><tr><th>Store</th><th>Consensus price</th><th>Observations</th><th>Confidence</th><th>Status</th><th>Last reported</th></tr></thead>
            <tbody>
              {consensus.map((c) => (
                <tr key={c.store_id}><td>{c.store}</td><td className="price">{inr(c.consensus_price)}</td>
                  <td>{c.agreeing} of {c.observations} agree</td><td>{c.confidence}</td>
                  <td>{c.status === "disputed" ? <span className="flag">⚑ disputed</span> : c.status}</td>
                  <td>{fmtTime(c.last_reported_at)}</td></tr>
              ))}
              {consensus.length === 0 && <tr><td colSpan={6}>No community observations yet — be the first below.</td></tr>}
            </tbody>
          </table>

          <h2>Submit an observation</h2>
          <form className="filters" onSubmit={submitCommunity}>
            <label>Store<select required value={cStore} onChange={(e) => setCStore(e.target.value)}>
              <option value="">Select store</option>
              {stores.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
            <label>Observed price (₹)<input required inputMode="numeric" value={cPrice}
              onChange={(e) => setCPrice(e.target.value)} placeholder="74999" /></label>
            <label>Your handle<input value={cWho} onChange={(e) => setCWho(e.target.value)}
              placeholder="one vote per handle" /></label>
            <label>Product URL<input value={cUrl} onChange={(e) => setCUrl(e.target.value)}
              placeholder="https://…" /></label>
            <label>Seller<input value={cSeller} onChange={(e) => setCSeller(e.target.value)} /></label>
            <button type="submit" disabled={!variant}>Submit</button>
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
      ) : (
        <table>
          <thead><tr><th>Store</th><th>Acquisition method</th><th>Automation works</th>
            <th>Last successful retrieval</th><th>Last error</th></tr></thead>
          <tbody>
            {stores.map((s) => (
              <tr key={s.id}><td>{s.name}</td><td>{s.acquisition_method ?? "—"}</td>
                <td>{s.automation_works == null ? "Unknown" : s.automation_works ? "Yes" : "No"}</td>
                <td>{fmtTime(s.last_success_at)}</td><td>{s.last_error ?? "—"}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      <footer>Community prices are labelled “Community” and are never retailer-verified. Stale &gt;12h · hidden &gt;48h.</footer>
    </div>
  );
}
