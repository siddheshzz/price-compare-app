export const inr = (n: number | null) => (n == null ? "—" : "₹" + n.toLocaleString("en-IN"));

export const storageLabel = (gb: number) => (gb >= 1024 ? `${gb / 1024} TB` : `${gb} GB`);

/** "OnePlus" + "OnePlus 15" -> "OnePlus 15"; "Google" + "Pixel 10" -> "Google Pixel 10". */
export const productName = (brand: string, model: string) =>
  model.toLowerCase().startsWith(brand.toLowerCase()) ? model : `${brand} ${model}`;
