import { useState } from "react";
import { addProduct } from "../api/admin";
import { ApiError } from "../api/client";
import { storageLabel } from "../lib/format";

const STORAGE_OPTIONS = [64, 128, 256, 512, 1024, 2048];
const RAM_OPTIONS = [4, 6, 8, 12, 16, 24];

interface Props {
  adminKey: string;
  brands: string[];
  onAdded: (message: string) => void;
}

/** Add a phone to the catalogue. The server then searches every store for it. */
export function AddProductForm({ adminKey, brands, onAdded }: Props) {
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [storages, setStorages] = useState<number[]>([]);
  const [ram, setRam] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);

  const toggle = (gb: number) =>
    setStorages((cur) => {
      setErrors((e) => ({ ...e, storages: "" }));
      return cur.includes(gb) ? cur.filter((x) => x !== gb) : [...cur, gb];
    });

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (!brand.trim()) next.brand = "Enter the brand, e.g. Google";
    if (!model.trim()) next.model = "Enter the model, e.g. Pixel 10";
    if (storages.length === 0) next.storages = "Pick at least one storage size";
    setErrors(next);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      const p = await addProduct(adminKey, {
        brand: brand.trim(),
        model: model.trim(),
        storages_gb: [...storages].sort((a, b) => a - b),
        ram_gb: ram ? Number(ram) : null,
      });
      onAdded(
        `${p.created ? "Added" : "Updated"} ${p.brand} ${p.model}. Searching every store now — ` +
          "confident matches go live by themselves, doubtful ones appear below for review.",
      );
      setBrand("");
      setModel("");
      setStorages([]);
      setRam("");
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
        <label className="field narrow">
          <span>RAM (optional)</span>
          <select value={ram} onChange={(e) => setRam(e.target.value)}>
            <option value="">Any</option>
            {RAM_OPTIONS.map((r) => <option key={r} value={r}>{r} GB</option>)}
          </select>
        </label>
      </div>
      <fieldset className="field">
        <legend>Storage sizes</legend>
        <div className="store-checks">
          {STORAGE_OPTIONS.map((gb) => (
            <label key={gb} className={`chip${storages.includes(gb) ? " on" : ""}`}>
              <input type="checkbox" checked={storages.includes(gb)} onChange={() => toggle(gb)} />
              {storageLabel(gb)}
            </label>
          ))}
        </div>
        {errors.storages && <span className="field-error">{errors.storages}</span>}
      </fieldset>
      <p className="field-help">
        Use the model name stores print in titles. Variants like Pro, Max, Ultra or FE are
        different phones — add them separately.
      </p>
      {errors.form && <p className="error" role="alert">{errors.form}</p>}
      <button type="submit" className="btn btn-primary" disabled={busy}>
        {busy ? "Adding…" : "Add phone and search stores"}
      </button>
    </form>
  );
}
