import { useEffect, useMemo, useState } from "react";
import { ComparisonTable } from "./components/ComparisonTable";
import { PriceHistory } from "./components/PriceHistory";
import { PhoneSelector } from "./components/PhoneSelector";
import { useCatalogue } from "./hooks/useCatalogue";
import { useColours } from "./hooks/useColours";
import { useCompare } from "./hooks/useCompare";
import { useHistory } from "./hooks/useHistory";
import { ReadingStatus } from "./lib/constants";

/** One clean page: pick a phone + storage, see store prices, lowest first. */
export default function App() {
  const { catalogue, state, error, retry } = useCatalogue();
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

  const variant = useMemo(() => {
    const product = catalogue.find((p) => `${p.brand}|${p.model}` === productKey);
    return product?.variants.find((v) => String(v.storage_gb) === storage) ?? null;
  }, [catalogue, productKey, storage]);

  const colours = useColours(variant?.id ?? null);
  const { rows } = useCompare(variant?.id ?? null, colour);
  const history = useHistory(variant?.id ?? null, colour);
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
      {state === "ready" && (
        <>
          <ComparisonTable rows={rows} />
          <PriceHistory series={history} defaultStore={lowestStore} />
          <p className="hint">Click a store to open its listing and verify the price.</p>
        </>
      )}
    </div>
  );
}
