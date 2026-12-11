import { useEffect, useMemo, useState } from "react";
import { discoverStore, refreshNow } from "./api/prices";
import { CommunityPanel } from "./components/CommunityPanel";
import { ComparisonTable } from "./components/ComparisonTable";
import { Filters } from "./components/Filters";
import { Header, type Page } from "./components/Header";
import { StoreStatusTable } from "./components/StoreStatusTable";
import { useCatalogue } from "./hooks/useCatalogue";
import { useCompare } from "./hooks/useCompare";
import { StoreName } from "./lib/constants";
import { storageLabel } from "./lib/format";

/** Composition only: filter state + pages. Data via hooks, UI via components. */
export default function App() {
  const { catalogue, stores, error } = useCatalogue();
  const [page, setPage] = useState<Page>("compare");
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [storage, setStorage] = useState("");
  const [colour, setColour] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // Default selection: Galaxy S25 256GB if present, else the first variant.
  useEffect(() => {
    if (!catalogue.length || model) return;
    const s25 = catalogue.find((p) => p.model === "Galaxy S25") ?? catalogue[0];
    const v = s25.variants.find((x) => x.storage_gb === 256) ?? s25.variants[0];
    setBrand(s25.brand); setModel(s25.model);
    if (v) setStorage(String(v.storage_gb));
  }, [catalogue, model]);

  const product = catalogue.find((p) => p.model === model);
  const variant = useMemo(
    () => product?.variants.find((v) => String(v.storage_gb) === storage && (v.colour ?? "") === colour) ?? null,
    [product, storage, colour]);
  const { rows, reload } = useCompare(variant?.id ?? null);

  async function runDiscovery(storeName: string) {
    if (!product || !storage) return;
    setBusy(true); setNotice(null);
    try {
      const res = await discoverStore(storeName, `${product.brand} ${product.model} ${storage}GB`);
      setNotice(`${storeName} discovery: ${res.saved ?? 0} saved, ${res.candidates ?? 0} candidates` +
        (res.blocked ? ` — blocked: ${res.blocked}` : ""));
      await reload();
    } catch (e) { setNotice(`Discovery failed: ${e}`); }
    setBusy(false);
  }

  async function runRefresh() {
    setBusy(true); setNotice(null);
    try {
      const res = await refreshNow();
      setNotice(`Refresh: ${res.refreshed ?? 0} refreshed, ${res.blocked ?? 0} blocked, ${res.errors ?? 0} errors`);
      await reload();
    } catch (e) { setNotice(`Refresh failed: ${e}`); }
    setBusy(false);
  }

  return (
    <div className="app">
      <Header page={page} onNavigate={setPage} />
      {error && <p className="error">{error}</p>}

      {page === "stores" ? (
        <StoreStatusTable stores={stores} />
      ) : (
        <>
          <Filters
            catalogue={catalogue} brand={brand} model={model} storage={storage} colour={colour}
            onBrand={(v) => { setBrand(v); setModel(""); setStorage(""); }}
            onModel={(v) => { setModel(v); setStorage(""); }}
            onStorage={setStorage} onColour={setColour}
            actions={page === "compare" ? (
              <>
                {[StoreName.AMAZON_IN, StoreName.FLIPKART, StoreName.APPLE_INDIA, StoreName.GIRIAS].map((s) => (
                  <button key={s} onClick={() => runDiscovery(s)} disabled={busy || !variant}>
                    {busy ? "Working…" : `${s} discovery`}</button>))}
                <button onClick={runRefresh} disabled={busy}>
                  Refresh all listings</button>
              </>
            ) : undefined}
          />
          {notice && page === "compare" && <p className="notice">{notice}</p>}
          {variant && page === "compare" && (
            <p className="variant-line">Variant #{variant.id} — {product?.brand} {product?.model},
              {storageLabel(variant.storage_gb)}{variant.ram_gb ? ` · ${variant.ram_gb} GB RAM` : " · RAM unverified"}
              {variant.colour ? ` · ${variant.colour}` : " · colour unverified"}. Sorted by lowest valid
              price; flagged readings are never shown as confirmed. Click a store name to open its listing.</p>
          )}

          {page === "compare" ? (
            <ComparisonTable rows={rows} />
          ) : (
            <CommunityPanel
              variantId={variant?.id ?? null}
              productLabel={`${product?.brand ?? ""} ${product?.model ?? ""}${variant ? ` · ${storageLabel(variant.storage_gb)}` : ""}`}
              stores={stores} />
          )}
        </>
      )}
      <footer>Click a store name to verify the price on the retailer site. Community prices are
        labelled “Community” and are never retailer-verified. Stale &gt;12h · hidden &gt;48h.</footer>
    </div>
  );
}
