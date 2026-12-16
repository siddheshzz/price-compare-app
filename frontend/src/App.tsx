import { useEffect, useMemo, useState } from "react";
import { ComparisonTable } from "./components/ComparisonTable";
import { PriceHistory } from "./components/PriceHistory";
import { PhoneSelector } from "./components/PhoneSelector";
import { StoreCoverage } from "./components/StoreCoverage";
import { useCatalogue } from "./hooks/useCatalogue";
import { useColours } from "./hooks/useColours";
import { useCompare } from "./hooks/useCompare";
import { useCoverage } from "./hooks/useCoverage";
import { useHistory } from "./hooks/useHistory";
import { DiscoveryState, ReadingStatus } from "./lib/constants";
import { productName } from "./lib/format";

const POLL_MS = 15_000; // while stores are being searched for a new phone

/** One clean page: pick a phone + storage, see store prices, lowest first. */
export default function App() {
  const { catalogue, state, error, retry, reload } = useCatalogue();
  const [version, setVersion] = useState(0);
  const [productKey, setProductKey] = useState("");
  const [storage, setStorage] = useState("");
  const [colour, setColour] = useState("");

  const defaultSelection = useMemo(() => {
    const p = catalogue.find((x) => x.model === "Galaxy S25") ?? catalogue[0];
    if (!p) return null;
    const v = p.variants.find((x) => x.storage_gb === 256) ?? p.variants[0];
    return { key: `${p.brand}|${p.model}`, storage: v ? String(v.storage_gb) : "" };
  }, [catalogue]);

  // Default: Galaxy S25 256GB if present, else the first phone/storage.
  useEffect(() => {
    if (!catalogue.length || productKey || !defaultSelection) return;
    setProductKey(defaultSelection.key);
    setStorage(defaultSelection.storage);
  }, [catalogue, productKey, defaultSelection]);

  const canReset =
    !!defaultSelection &&
    (productKey !== defaultSelection.key || storage !== defaultSelection.storage || colour !== "");
  const resetFilters = () => {
    if (!defaultSelection) return;
    setProductKey(defaultSelection.key);
    setStorage(defaultSelection.storage);
    setColour("");
  };

  const product = useMemo(
    () => catalogue.find((p) => `${p.brand}|${p.model}` === productKey) ?? null,
    [catalogue, productKey],
  );
  const variant = useMemo(
    () => product?.variants.find((v) => String(v.storage_gb) === storage) ?? null,
    [product, storage],
  );

  // A newly added phone is searched in the background: poll until it is done
  // so its prices appear without a manual reload.
  const searching =
    product?.discovery_state === DiscoveryState.QUEUED ||
    product?.discovery_state === DiscoveryState.RUNNING;
  useEffect(() => {
    if (!searching) return;
    const timer = setInterval(() => {
      reload();
      setVersion((n) => n + 1);
    }, POLL_MS);
    return () => clearInterval(timer);
  }, [searching, reload]);
  // One last refresh of the prices when a search finishes.
  useEffect(() => {
    if (product?.discovery_state === DiscoveryState.DONE) setVersion((n) => n + 1);
  }, [product?.discovery_state]);

  const colours = useColours(variant?.id ?? null, version);
  const { rows } = useCompare(variant?.id ?? null, colour, version);
  const history = useHistory(variant?.id ?? null, colour, version);
  const coverage = useCoverage(variant?.id ?? null, version);
  const lowestStore = rows.find((r) => r.status === ReadingStatus.ACCEPTED)?.store;

  return (
    <div className="app">
      <h1>Phone prices</h1>
      <PhoneSelector
        catalogue={catalogue}
        productKey={productKey}
        storage={storage}
        colours={colours}
        colour={colour}
        onColour={setColour}
        onProduct={(key) => {
          setColour("");
          setProductKey(key);
          const p = catalogue.find((x) => `${x.brand}|${x.model}` === key);
          const v = p?.variants.find((x) => x.storage_gb === 256) ?? p?.variants[0];
          setStorage(v ? String(v.storage_gb) : "");
        }}
        onStorage={(gb) => { setColour(""); setStorage(gb); }}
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
          <span>
            Searching stores for {product ? productName(product.brand, product.model) : "this phone"}… new prices appear here
            automatically.
          </span>
        </div>
      )}
      {state === "ready" && (
        <>
          <ComparisonTable rows={rows} />
          <StoreCoverage rows={coverage} />
          <PriceHistory series={history} defaultStore={lowestStore} />
          <p className="hint">
            Click a store to open its listing and verify the price. · <a href="/admin">Admin</a>
          </p>
        </>
      )}
    </div>
  );
}
