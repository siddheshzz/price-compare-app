// Dev (Vite on :5173): call the backend directly on :8000.
// Production build (nginx): same-origin /api, proxied to the backend service.
const BASE =
  import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "http://localhost:8000" : "/api");

/**
 * Cold-start tolerance: the hosted backend (Render free tier) sleeps when idle
 * and takes ~1 minute to wake. While it wakes, requests fail at the network
 * level (no CORS headers on the interstitial), return 502/503/504, or return a
 * non-JSON loading page. Those are retried with backoff inside this window;
 * real API errors (4xx, other 5xx) fail immediately.
 */
const RETRY_WINDOW_MS = 120_000;
const ATTEMPT_TIMEOUT_MS = 30_000;
const RETRYABLE_STATUS = new Set([502, 503, 504]);

export type RetryInfo = { attempt: number; elapsedMs: number };
export type GetOptions = { onRetry?: (info: RetryInfo) => void };

class RetryableError extends Error {}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function attempt<T>(url: string): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ATTEMPT_TIMEOUT_MS);
  try {
    let r: Response;
    try {
      r = await fetch(url, { signal: ctrl.signal });
    } catch (e) {
      // Network failure, CORS failure while waking, or our own timeout.
      throw new RetryableError(`network error: ${e}`);
    }
    if (RETRYABLE_STATUS.has(r.status)) throw new RetryableError(`status ${r.status}`);
    if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
    if (!(r.headers.get("content-type") ?? "").includes("application/json")) {
      throw new RetryableError("non-JSON response (server still waking up)");
    }
    return (await r.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export async function getJson<T>(path: string, opts: GetOptions = {}): Promise<T> {
  const url = `${BASE}${path}`;
  const start = Date.now();
  for (let n = 1; ; n++) {
    try {
      return await attempt<T>(url);
    } catch (e) {
      const elapsedMs = Date.now() - start;
      if (!(e instanceof RetryableError) || elapsedMs >= RETRY_WINDOW_MS) throw e;
      opts.onRetry?.({ attempt: n, elapsedMs });
      await sleep(Math.min(2000 * n, 8000)); // 2s, 4s, 6s, then every 8s
    }
  }
}
