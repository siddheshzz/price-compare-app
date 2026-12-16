export const inr = (n: number | null) => (n == null ? "—" : "₹" + n.toLocaleString("en-IN"));

export const storageLabel = (gb: number) => (gb >= 1024 ? `${gb / 1024} TB` : `${gb} GB`);

/** "OnePlus" + "OnePlus 15" -> "OnePlus 15"; "Google" + "Pixel 10" -> "Google Pixel 10". */
export const productName = (brand: string, model: string) =>
  model.toLowerCase().startsWith(brand.toLowerCase()) ? model : `${brand} ${model}`;

/** "12 GB + 256 GB" (RAM + storage), or just "256 GB" when RAM is not pinned. */
export const variantLabel = (ramGb: number | null, storageGb: number) =>
  ramGb == null ? storageLabel(storageGb) : `${ramGb} GB + ${storageLabel(storageGb)}`;

const asDate = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");

/** "just now", "3 h ago", "2 days ago". */
export function timeAgo(iso: string, now = Date.now()): string {
  const mins = Math.max(0, Math.round((now - asDate(iso).getTime()) / 60000));
  if (mins < 2) return "just now";
  if (mins < 60) return `${mins} min ago`;
  const hours = Math.round(mins / 60);
  if (hours < 36) return `${hours} h ago`;
  return `${Math.round(hours / 24)} days ago`;
}

export const parseIso = asDate;

export const shortDate = (iso: string | number) =>
  (typeof iso === "number" ? new Date(iso) : asDate(iso)).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
  });
