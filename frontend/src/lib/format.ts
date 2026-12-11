export const inr = (n: number | null) => (n == null ? "—" : "₹" + n.toLocaleString("en-IN"));

export function sourceLabel(source: string): string {
  return { public_api: "API", browser: "Browser", community: "Community",
           html: "HTML", manual_test: "Test data" }[source] ?? source;
}

export function fmtTime(iso: string | null) {
  if (!iso) return "never";
  const d = new Date(iso.includes("Z") || iso.includes("+") ? iso : iso + "Z");
  return d.toLocaleString("en-IN", { hour12: false });
}

export const storageLabel = (gb: number) => (gb >= 1024 ? `${gb / 1024} TB` : `${gb} GB`);
