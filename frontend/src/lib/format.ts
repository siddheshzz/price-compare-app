export const inr = (n: number | null) => (n == null ? "—" : "₹" + n.toLocaleString("en-IN"));

export const storageLabel = (gb: number) => (gb >= 1024 ? `${gb / 1024} TB` : `${gb} GB`);
