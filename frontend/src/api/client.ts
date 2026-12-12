const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}
