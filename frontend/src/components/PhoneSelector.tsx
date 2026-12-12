import { storageLabel } from "../lib/format";
import type { Product } from "../types";

interface Props {
  catalogue: Product[];
  productKey: string; // "Brand|Model"
  storage: string;
  colours: string[];
  colour: string;
  onProduct: (key: string) => void;
  onStorage: (storage: string) => void;
  onColour: (colour: string) => void;
  onReset: () => void;
  canReset: boolean;
}

/** The only controls on the page: phone, storage, colour. */
export function PhoneSelector({ catalogue, productKey, storage, colours, colour,
                                onProduct, onStorage, onColour, onReset, canReset }: Props) {
  const brands = Array.from(new Set(catalogue.map((p) => p.brand)));
  const product = catalogue.find((p) => `${p.brand}|${p.model}` === productKey);
  const storages = Array.from(new Set((product?.variants ?? []).map((v) => v.storage_gb))).sort(
    (a, b) => a - b);

  return (
    <section className="selector">
      <select value={productKey} onChange={(e) => onProduct(e.target.value)} aria-label="Phone">
        {catalogue.length === 0 && <option value="">Loading phones…</option>}
        {brands.map((brand) => (
          <optgroup key={brand} label={brand}>
            {catalogue.filter((p) => p.brand === brand).map((p) => (
              <option key={p.id} value={`${p.brand}|${p.model}`}>{p.model}</option>
            ))}
          </optgroup>
        ))}
      </select>
      <select value={storage} onChange={(e) => onStorage(e.target.value)} aria-label="Storage">
        {storages.map((gb) => (
          <option key={gb} value={gb}>{storageLabel(gb)}</option>
        ))}
      </select>
      <select value={colour} onChange={(e) => onColour(e.target.value)} aria-label="Colour">
        <option value="">Any colour</option>
        {colours.map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </select>
      <button type="button" className="reset-btn" onClick={onReset} disabled={!canReset}>
        Reset filters
      </button>
    </section>
  );
}
