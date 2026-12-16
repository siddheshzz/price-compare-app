import { useEffect, useMemo, useState } from "react";
import { ComparisonTable } from "./components/ComparisonTable";
import { PhoneSearch } from "./components/PhoneSearch";
import { PhoneSelector } from "./components/PhoneSelector";
import { PriceHistory } from "./components/PriceHistory";
import { StatusLegend } from "./components/StatusLegend";
import { StoreCoverage } from "./components/StoreCoverage";
import { ThemeToggle } from "./components/ThemeToggle";
import { useAutoRefresh } from "./hooks/useAutoRefresh";
import { useCatalogue } from "./hooks/useCatalogue";
import { useColours } from "./hooks/useColours";
import { useCompare } from "./hooks/useCompare";
import { useCoverage } from "./hooks/useCoverage";
import { useHistory } from "./hooks/useHistory";
import { useTheme } from "./hooks/useTheme";
import { DiscoveryState } from "./lib/constants";
import { productName, timeAgo } from "./lib/format";
import type { Product } from "./types";

const POLL_MS = 15_000; // while stores are being searched for a new phone
const LIVE_MS = 60_000; // otherwise: new phones (user requests) and price changes

/** The default variant of a phone: 256 GB if sold, else its smallest size. */
function defaultVariantId(p: Product | undefined): string {
  const sorted = [...(p?.variants ?? [])].sort(
    (a, b) => a.storage_gb - b.storage_gb || (a.ram_gb ?? 0) - (b.ram_gb ?? 0));
  const v = sorted.find((x) => x.storage_gb === 256) ?? sorted[0];
  return v ? String(v.id) : "";
}

/** One page: find a phone, pick RAM + storage, compare store prices and history. */
export default function App() {
  const { catalogue, state, error, retry, reload } = useCatalogue();
  const { theme, toggle } = useTheme();
  const [version, setVersion] = useState(0);
  const [updatedAt, setUpdatedAt] = useState(() => new Date().toISOString());
  const [, setClock] = useState(0); // re-render the "updated … ago" note
  const [productKey, setProductKey] = useState("");
  const [variantId, setVariantId] = useState("");
  const [colour, setColour] = useState("");

  const defaultSelection = useMemo(() => {
    const p = catalogue.find((x) => x.model === "Galaxy S25") ?? catalogue[0];
    return p ? { key: `${p.brand}|${p.model}`, variantId: defaultVariantId(p) } : null;
  }, [catalogue]);

  useEffect(() => {
    if (!catalogue.length || productKey || !defaultSelection) return;
    setProductKey(defaultSelection.key);
    setVariantId(defaultSelection.variantId);
  }, [catalogue, productKey, defaultSelection]);

  const product = useMemo(
    () => catalogue.find((p) => `${p.brand}|${p.model}` === productKey) ?? null,
    [catalogue, productKey],
  );
  const variant = useMemo(
    () => product?.variants.find((v) => String(v.id) === variantId) ?? null,
    [product, variantId],
  );
  // Sizes discovered while the page is open: select one once it exists.
  useEffect(() => {
    if (product && !variant && product.variants.length) setVariantId(defaultVariantId(product));
  }, [product, variant]);

  const canReset = !!defaultSelection &&
    (productKey !== defaultSelection.key || variantId !== defaultSelection.variantId || colour !== "");
  const resetFilters = () => {
    if (!defaultSelection) return;
    setProductKey(defaultSelection.key);
    setVariantId(defaultSelection.variantId);
    setColour("");
  };

  // A newly added phone is searched in the background: poll until done so its
  // prices (and any new RAM/storage sizes) appear without a reload.
  const searching =
    product?.discovery_state === DiscoveryState.QUEUED ||
    product?.discovery_state === DiscoveryState.RUNNING;
  useEffect(() => {
    if (!searching) return;
    const timer = setInterval(() => { reload(); setVersion((n) => n + 1); }, POLL_MS);
    return () => clearInterval(timer);
  }, [searching, reload]);
  useEffect(() => {
    if (product?.discovery_state === DiscoveryState.DONE) setVersion((n) => n + 1);
  }, [product?.discovery_state]);

  // Live page: new phones from other people's requests and price changes from
  // the scheduled refresh appear without pressing reload.
  useAutoRefresh(() => {
    reload();
    setVersion((n) => n + 1);
    setUpdatedAt(new Date().toISOString());
  }, LIVE_MS, state === "ready");
  useAutoRefresh(() => setClock((n) => n + 1), 20_000, state === "ready");

  const variantKey = variant?.id ?? null;
  const colours = useColours(variantKey, version);
  const { rows } = useCompare(variantKey, colour, version);
  const history = useHistory(variantKey, colour, version);
  const coverage = useCoverage(variantKey, version);

  const name = product ? productName(product.brand, product.model) : "this phone";
  const emptyText = searching
    ? `Still searching stores for ${name} — prices appear here automatically.`
    : !variant
      ? `No sizes found for ${name} yet.`
      : "No store has a price for this size right now — see “Other stores” for why.";

  return (
    <div className="app wide">
      <header className="page-head">
        <h1>Phone prices</h1>
        <div className="head-actions">
          {state === "ready" && (
            <span className="live-note" aria-live="off">Updates automatically · {timeAgo(updatedAt)}</span>
          )}
          <ThemeToggle theme={theme} onToggle={toggle} />
          <a className="hint" href="/admin">Admin</a>
        </div>
      </header>
      {state === "ready" && (
        <PhoneSearch
          catalogue={catalogue}
          onAdded={reload}
          onPick={(p, vid) => {
            setProductKey(`${p.brand}|${p.model}`);
            setVariantId(vid != null ? String(vid) : defaultVariantId(p));
            setColour("");
          }}
        />
      )}
      <PhoneSelector
        catalogue={catalogue}
        productKey={productKey}
        variantId={variantId}
        colours={colours}
        colour={colour}
        onColour={setColour}
        onProduct={(key) => {
          setColour("");
          setProductKey(key);
          setVariantId(defaultVariantId(catalogue.find((x) => `${x.brand}|${x.model}` === key)));
        }}
        onVariant={(id) => { setColour(""); setVariantId(id); }}
        onReset={resetFilters}
        canReset={canReset}
      />
      {(state === "loading" || state === "waking") && (
        <div className="notice" role="status" aria-live="polite">
          <span className="spinner" aria-hidden="true" />
          {state === "waking" ? (
            <span>
              Waking up the server… The free hosting tier sleeps when idle, so the first
              load can take up to a minute.
            </span>
          ) : (
            <span>Loading prices…</span>
          )}
        </div>
      )}
      {state === "error" && (
        <div className="error-box" role="alert">
          <p className="error">{error}</p>
          <button type="button" className="retry" onClick={retry}>Try again</button>
        </div>
      )}
      {state === "ready" && searching && (
        <div className="notice" role="status" aria-live="polite">
          <span className="spinner" aria-hidden="true" />
          <span>Searching stores for {name}… new prices and sizes appear here automatically.</span>
        </div>
      )}
      {state === "ready" && (
        <div className="layout">
          <div className="col-prices">
            <ComparisonTable rows={rows} emptyText={emptyText} />
            <StatusLegend />
            <StoreCoverage rows={coverage} />
            <p className="hint">Click a store to open its listing and verify the price.</p>
          </div>
          <div className="col-history">
            <PriceHistory series={history} dark={theme === "dark"} />
          </div>
        </div>
      )}
    </div>
  );
}
