import type { ReactNode } from "react";
import { storageLabel } from "../lib/format";
import type { Product } from "../types";

interface Props {
  catalogue: Product[];
  brand: string; model: string; storage: string; colour: string;
  onBrand: (v: string) => void; onModel: (v: string) => void;
  onStorage: (v: string) => void; onColour: (v: string) => void;
  actions?: ReactNode;
}

/** Brand/model/storage/colour cascade. Presentational only — state lives in App. */
export function Filters({ catalogue, brand, model, storage, colour,
                          onBrand, onModel, onStorage, onColour, actions }: Props) {
  const models = catalogue.filter((p) => !brand || p.brand === brand);
  const product = catalogue.find((p) => p.model === model);
  const colours = Array.from(new Set((product?.variants ?? []).map((v) => v.colour ?? "")));

  return (
    <section className="filters">
      <label>Brand
        <select value={brand} onChange={(e) => onBrand(e.target.value)}>
          <option value="">All</option>
          {Array.from(new Set(catalogue.map((p) => p.brand))).map((b) => <option key={b}>{b}</option>)}
        </select></label>
      <label>Model
        <select value={model} onChange={(e) => onModel(e.target.value)}>
          <option value="">Select model</option>
          {models.map((p) => <option key={p.id} value={p.model}>{p.model}</option>)}
        </select></label>
      <label>Storage
        <select value={storage} onChange={(e) => onStorage(e.target.value)}>
          <option value="">Select storage</option>
          {(product?.variants ?? []).map((v) => (
            <option key={v.id} value={v.storage_gb}>{storageLabel(v.storage_gb)}</option>))}
        </select></label>
      <label>Colour
        <select value={colour} onChange={(e) => onColour(e.target.value)}>
          <option value="">Any (unverified)</option>
          {colours.filter(Boolean).map((c) => <option key={c} value={c}>{c}</option>)}
        </select></label>
      {actions}
    </section>
  );
}
