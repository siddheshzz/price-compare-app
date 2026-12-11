import { useEffect, useMemo, useState } from "react";
import { api, inr, sourceLabel, type Product, type CompareRow, type StoreRow } from "./api";

type Page = "compare" | "stores";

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
