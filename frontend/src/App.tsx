import { useEffect, useMemo, useState } from "react";
import { ComparisonTable } from "./components/ComparisonTable";
import { PhoneSelector } from "./components/PhoneSelector";
import { useCatalogue } from "./hooks/useCatalogue";
import { useCompare } from "./hooks/useCompare";

/** One clean page: pick a phone + storage, see store prices, lowest first. */
export default function App() {
  const { catalogue, error } = useCatalogue();
  const [productKey, setProductKey] = useState("");
  const [storage, setStorage] = useState("");

  // Default: Galaxy S25 256GB if present, else the first phone/storage.
  useEffect(() => {
    if (!catalogue.length || productKey) return;
    const p = catalogue.find((x) => x.model === "Galaxy S25") ?? catalogue[0];
    const v = p.variants.find((x) => x.storage_gb === 256) ?? p.variants[0];
    setProductKey(`${p.brand}|${p.model}`);
    if (v) setStorage(String(v.storage_gb));
  }, [catalogue, productKey]);

  const variant = useMemo(() => {
    const product = catalogue.find((p) => `${p.brand}|${p.model}` === productKey);
    return product?.variants.find((v) => String(v.storage_gb) === storage) ?? null;
  }, [catalogue, productKey, storage]);

  const { rows } = useCompare(variant?.id ?? null);

  return (
    <div className="app">
      <h1>Phone prices</h1>
      <PhoneSelector
        catalogue={catalogue}
        productKey={productKey}
        storage={storage}
        onProduct={(key) => {
          setProductKey(key);
          const p = catalogue.find((x) => `${x.brand}|${x.model}` === key);
          const v = p?.variants.find((x) => x.storage_gb === 256) ?? p?.variants[0];
          setStorage(v ? String(v.storage_gb) : "");
        }}
        onStorage={setStorage}
      />
      {error && <p className="error">{error}</p>}
      <ComparisonTable rows={rows} />
      <p className="hint">Click a store to open its listing and verify the price.</p>
    </div>
  );
}
