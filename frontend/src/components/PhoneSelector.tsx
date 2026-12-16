import { productName, variantLabel } from "../lib/format";
import type { Product } from "../types";

interface Props {
  catalogue: Product[];
  productKey: string; // "Brand|Model"
  variantId: string;
  colours: string[];
  colour: string;
  onProduct: (key: string) => void;
  onVariant: (variantId: string) => void;
  onColour: (colour: string) => void;
  onReset: () => void;
  canReset: boolean;
}

/** Phone, RAM + storage, colour. */
export function PhoneSelector({ catalogue, productKey, variantId, colours, colour,
                                onProduct, onVariant, onColour, onReset, canReset }: Props) {
  const brands = Array.from(new Set(catalogue.map((p) => p.brand)));
  const product = catalogue.find((p) => `${p.brand}|${p.model}` === productKey);
  const variants = [...(product?.variants ?? [])].sort(
    (a, b) => a.storage_gb - b.storage_gb || (a.ram_gb ?? 0) - (b.ram_gb ?? 0));

  return (
    <section className="selector">
      <select value={productKey} onChange={(e) => onProduct(e.target.value)} aria-label="Phone">
        {catalogue.length === 0 && <option value="">Loading phones…</option>}
        {brands.map((brand) => (
          <optgroup key={brand} label={brand}>
            {catalogue.filter((p) => p.brand === brand).map((p) => (
              <option key={p.id} value={`${p.brand}|${p.model}`}>{productName(p.brand, p.model)}</option>
            ))}
          </optgroup>
        ))}
      </select>
      <select value={variantId} onChange={(e) => onVariant(e.target.value)} aria-label="RAM and storage"
              disabled={variants.length === 0}>
        {variants.length === 0 && <option value="">Sizes appear once stores are searched</option>}
        {variants.map((v) => (
          <option key={v.id} value={v.id}>{variantLabel(v.ram_gb, v.storage_gb)}</option>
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
