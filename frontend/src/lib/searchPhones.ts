import { variantLabel } from "./format";
import type { Product, Variant } from "../types";

export interface Suggestion {
  product: Product;
  variant: Variant | null; // null = the phone exists but has no sizes yet
  label: string;
}

export interface QuerySizes {
  ramGb: number | null;
  storageGb: number | null;
  words: string[]; // remaining words, lower-case, no spaces inside tokens
}

const STORAGE = new Set([16, 32, 64, 128, 256, 512, 1024, 2048]);

/** Pull RAM/storage out of a free-text query: "12/256", "12gb ram", "256gb", "1tb". */
export function parseSizes(query: string): QuerySizes {
  let q = ` ${query.toLowerCase()} `;
  let ramGb: number | null = null;
  let storageGb: number | null = null;
  const pair = q.match(/(\d{1,2})\s*(?:gb)?\s*[/+]\s*(\d{2,4})\s*(gb|tb)?/);
  if (pair) {
    ramGb = Number(pair[1]);
    storageGb = Number(pair[2]) * (pair[3] === "tb" ? 1024 : 1);
    q = q.replace(pair[0], " ");
  }
  const ram = q.match(/(\d{1,2})\s*gb\s*ram/);
  if (ram) {
    ramGb = Number(ram[1]);
    q = q.replace(ram[0], " ");
  }
  for (const m of Array.from(q.matchAll(/(\d{1,4})\s*(gb|tb)\b/g))) {
    const gb = Number(m[1]) * (m[2] === "tb" ? 1024 : 1);
    // "16gb" on a phone means RAM; storage starts at 32 GB in practice.
    if (gb <= 24 && ramGb == null) ramGb = gb;
    else if (STORAGE.has(gb) && storageGb == null) storageGb = gb;
    q = q.replace(m[0], " ");
  }
  let words = q.replace(/\b(ram|rom|storage|phone|mobile|5g)\b/g, " ").split(/\s+/).filter(Boolean);
  // "pixel 10 256": a bare trailing size is storage when the model has a number.
  const last = words[words.length - 1];
  if (words.length >= 2 && /^\d+$/.test(last) && STORAGE.has(Number(last)) && Number(last) >= 64
      && words.slice(0, -1).some((w) => /\d/.test(w))) {
    storageGb = storageGb ?? Number(last);
    words = words.slice(0, -1);
  }
  return { ramGb, storageGb, words };
}

const squash = (s: string) => s.toLowerCase().replace(/[\s\-+]/g, "");

/** Catalogue variants matching the query's words and sizes, best first. */
export function suggest(catalogue: Product[], query: string, limit = 8): Suggestion[] {
  const { ramGb, storageGb, words } = parseSizes(query);
  if (words.length === 0) return [];
  const out: Suggestion[] = [];
  for (const product of catalogue) {
    const name = squash(`${product.brand} ${product.model}`);
    if (!words.every((w) => name.includes(squash(w)))) continue;
    // Prefer exact model length (S25 before S25 Ultra for "s25").
    const variants = product.variants
      .filter((v) => (storageGb == null || v.storage_gb === storageGb)
        && (ramGb == null || v.ram_gb == null || v.ram_gb === ramGb))
      .sort((a, b) => a.storage_gb - b.storage_gb || (a.ram_gb ?? 0) - (b.ram_gb ?? 0));
    if (product.variants.length === 0) {
      out.push({ product, variant: null, label: "sizes appear once stores are searched" });
    }
    for (const v of variants) out.push({ product, variant: v, label: variantLabel(v.ram_gb, v.storage_gb) });
  }
  return out
    .sort((a, b) => squash(a.product.model).length - squash(b.product.model).length)
    .slice(0, limit);
}
