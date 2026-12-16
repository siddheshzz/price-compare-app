import { productName, storageLabel } from "../lib/format";
import type { Product, Variant } from "../types";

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

const ANY = "any";
const ramKey = (v: Variant) => (v.ram_gb == null ? ANY : String(v.ram_gb));
const byStorage = (a: Variant, b: Variant) => a.storage_gb - b.storage_gb || (a.ram_gb ?? 0) - (b.ram_gb ?? 0);

/** Phone, RAM, storage, colour. RAM and storage are separate choices; a
 * storage only sold with another RAM says so, and picking it switches RAM. */
export function PhoneSelector({ catalogue, productKey, variantId, colours, colour,
                                onProduct, onVariant, onColour, onReset, canReset }: Props) {
  const brands = Array.from(new Set(catalogue.map((p) => p.brand)));
  const product = catalogue.find((p) => `${p.brand}|${p.model}` === productKey);
  const variants = [...(product?.variants ?? [])].sort(byStorage);
  const current = variants.find((v) => String(v.id) === variantId) ?? null;
  const currentRam = current ? ramKey(current) : ANY;

  const rams = Array.from(new Set(variants.map(ramKey)))
    .sort((a, b) => (a === ANY ? -1 : b === ANY ? 1 : Number(a) - Number(b)));
  const storages = Array.from(new Set(variants.map((v) => v.storage_gb))).sort((a, b) => a - b);

  // Variant for a storage: same RAM if sold, else a RAM-agnostic one, else the smallest RAM.
  const forStorage = (gb: number) => {
    const options = variants.filter((v) => v.storage_gb === gb);
    return options.find((v) => ramKey(v) === currentRam)
      ?? options.find((v) => v.ram_gb == null) ?? options[0];
  };
  // Variant for a RAM: same storage if sold, else the closest storage.
  const forRam = (ram: string) => {
    const options = variants.filter((v) => ramKey(v) === ram);
    const gb = current?.storage_gb ?? 256;
    return options.find((v) => v.storage_gb === gb)
      ?? [...options].sort((a, b) => Math.abs(a.storage_gb - gb) - Math.abs(b.storage_gb - gb))[0];
  };

  const noSizes = variants.length === 0;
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
      <select value={currentRam} aria-label="RAM" disabled={noSizes || rams.length < 2 && rams[0] === ANY}
              onChange={(e) => { const v = forRam(e.target.value); if (v) onVariant(String(v.id)); }}>
        {noSizes && <option value={ANY}>RAM</option>}
        {rams.map((r) => (
          <option key={r} value={r}>{r === ANY ? (rams.length === 1 ? "RAM not listed" : "Any RAM") : `${r} GB RAM`}</option>
        ))}
      </select>
      <select value={current ? String(current.storage_gb) : ""} aria-label="Storage" disabled={noSizes}
              onChange={(e) => { const v = forStorage(Number(e.target.value)); if (v) onVariant(String(v.id)); }}>
        {noSizes && <option value="">Sizes appear once stores are searched</option>}
        {storages.map((gb) => {
          const v = forStorage(gb);
          const otherRam = v && current && ramKey(v) !== currentRam && v.ram_gb != null;
          return (
            <option key={gb} value={gb}>
              {storageLabel(gb)}{otherRam ? ` · with ${v.ram_gb} GB RAM` : ""}
            </option>
          );
        })}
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
