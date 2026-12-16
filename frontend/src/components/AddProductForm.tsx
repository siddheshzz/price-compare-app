import { useState } from "react";
import { addProduct } from "../api/admin";
import { ApiError } from "../api/client";
import { storageLabel, variantLabel } from "../lib/format";

const STORAGE_OPTIONS = [64, 128, 256, 512, 1024, 2048];
const RAM_OPTIONS = [4, 6, 8, 12, 16, 24];

interface Size { storage_gb: number; ram_gb: number | null }

interface Props {
  adminKey: string;
  brands: string[];
  onAdded: (message: string) => void;
}

/** Add a phone with the RAM + storage combinations it is sold in. Stores are
 * then searched; any other combination a store sells is added automatically. */
export function AddProductForm({ adminKey, brands, onAdded }: Props) {
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [ram, setRam] = useState("");
  const [storage, setStorage] = useState("256");
  const [sizes, setSizes] = useState<Size[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const same = (a: Size, b: Size) => a.storage_gb === b.storage_gb && a.ram_gb === b.ram_gb;

  function addSize() {
    const size = { storage_gb: Number(storage), ram_gb: ram ? Number(ram) : null };
    setSizes((cur) => (cur.some((s) => same(s, size)) ? cur : [...cur, size]
      .sort((a, b) => a.storage_gb - b.storage_gb || (a.ram_gb ?? 0) - (b.ram_gb ?? 0))));
    setErrors((e) => ({ ...e, sizes: "" }));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (!brand.trim()) next.brand = "Enter the brand, e.g. Google";
    if (!model.trim()) next.model = "Enter the model, e.g. Pixel 10";
    if (sizes.length === 0) next.sizes = "Add at least one RAM + storage size";
    setErrors(next);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      const p = await addProduct(adminKey, { brand: brand.trim(), model: model.trim(), variants: sizes });
      onAdded(
        `${p.created ? "Added" : "Updated"} ${p.brand} ${p.model}. Searching every store now — ` +
          "other RAM/storage sizes stores sell are added automatically; doubtful listings appear " +
          "below for review.",
      );
      setBrand("");
      setModel("");
      setSizes([]);
    } catch (err) {
      setErrors({ form: err instanceof ApiError ? err.detail : "Couldn't reach the server." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <div className="form-row">
        <label className="field">
          <span>Brand</span>
          <input value={brand} list="brand-options" placeholder="Google" autoComplete="off"
                 onChange={(e) => { setBrand(e.target.value); setErrors((x) => ({ ...x, brand: "" })); }}
                 aria-invalid={!!errors.brand} />
          <datalist id="brand-options">
            {brands.map((b) => <option key={b} value={b} />)}
          </datalist>
          {errors.brand && <span className="field-error">{errors.brand}</span>}
        </label>
        <label className="field">
          <span>Model</span>
          <input value={model} placeholder="Pixel 10" autoComplete="off"
                 onChange={(e) => { setModel(e.target.value); setErrors((x) => ({ ...x, model: "" })); }}
                 aria-invalid={!!errors.model} />
          {errors.model && <span className="field-error">{errors.model}</span>}
        </label>
      </div>
      <fieldset className="field">
        <legend>Sizes (RAM + storage)</legend>
        <div className="form-row size-picker">
          <label className="field narrow">
            <span>RAM</span>
            <select value={ram} aria-label="RAM" onChange={(e) => setRam(e.target.value)}>
              <option value="">Any RAM</option>
              {RAM_OPTIONS.map((r) => <option key={r} value={r}>{r} GB</option>)}
            </select>
          </label>
          <label className="field narrow">
            <span>Storage</span>
            <select value={storage} aria-label="Storage" onChange={(e) => setStorage(e.target.value)}>
              {STORAGE_OPTIONS.map((gb) => <option key={gb} value={gb}>{storageLabel(gb)}</option>)}
            </select>
          </label>
          <button type="button" className="btn add-size" onClick={addSize}>Add size</button>
        </div>
        <div className="store-checks" aria-live="polite">
          {sizes.map((s) => (
            <span key={`${s.ram_gb}-${s.storage_gb}`} className="chip on">
              {variantLabel(s.ram_gb, s.storage_gb)}
              <button type="button" className="chip-x" aria-label={`Remove ${variantLabel(s.ram_gb, s.storage_gb)}`}
                      onClick={() => setSizes((cur) => cur.filter((x) => !same(x, s)))}>×</button>
            </span>
          ))}
          {sizes.length === 0 && <span className="hint">No sizes yet.</span>}
        </div>
        {errors.sizes && <span className="field-error">{errors.sizes}</span>}
      </fieldset>
      <p className="field-help">
        Use the model name stores print in titles. Pro, Max, Ultra or FE are different phones —
        add them separately. Any other RAM/storage size a store sells is added for you.
      </p>
      {errors.form && <p className="error" role="alert">{errors.form}</p>}
      <button type="submit" className="btn btn-primary" disabled={busy}>
        {busy ? "Adding…" : "Add phone and search stores"}
      </button>
    </form>
  );
}
