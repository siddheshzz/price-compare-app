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
export type GetOptions = {
  onRetry?: (info: RetryInfo) => void;
  headers?: Record<string, string>;
};

/** An HTTP error from the API itself (not a cold start): status + detail. */
export class ApiError extends Error {
  constructor(public status: number, public detail: string) {
    super(`${status} ${detail}`);
  }
}

async function errorDetail(r: Response): Promise<string> {
  const text = await r.text();
  try {
    const body = JSON.parse(text);
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return body.detail.map((d: { msg?: string }) => d.msg).join("; ");
  } catch {
    /* not JSON */
  }
  return text;
}

class RetryableError extends Error {}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function attempt<T>(url: string, init: RequestInit = {}): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ATTEMPT_TIMEOUT_MS);
  try {
    let r: Response;
    try {
      r = await fetch(url, { ...init, signal: ctrl.signal });
    } catch (e) {
      // Network failure, CORS failure while waking, or our own timeout.
      throw new RetryableError(`network error: ${e}`);
    }
    if (RETRYABLE_STATUS.has(r.status)) throw new RetryableError(`status ${r.status}`);
    if (!r.ok) throw new ApiError(r.status, await errorDetail(r));
    if (!(r.headers.get("content-type") ?? "").includes("application/json")) {
      throw new RetryableError("non-JSON response (server still waking up)");
    }
    return (await r.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

async function withRetry<T>(path: string, init: RequestInit, opts: GetOptions): Promise<T> {
  const url = `${BASE}${path}`;
  const start = Date.now();
  for (let n = 1; ; n++) {
    try {
      return await attempt<T>(url, init);
    } catch (e) {
      const elapsedMs = Date.now() - start;
      if (!(e instanceof RetryableError) || elapsedMs >= RETRY_WINDOW_MS) throw e;
      opts.onRetry?.({ attempt: n, elapsedMs });
      await sleep(Math.min(2000 * n, 8000)); // 2s, 4s, 6s, then every 8s
    }
  }
}

export function getJson<T>(path: string, opts: GetOptions = {}): Promise<T> {
  return withRetry<T>(path, { headers: opts.headers }, opts);
}

/** POST/PUT with a JSON body. Retried only while the server is waking up
 * (the admin actions it is used for are idempotent). */
export function sendJson<T>(
  method: "POST" | "PUT",
  path: string,
  body?: unknown,
  opts: GetOptions = {},
): Promise<T> {
  return withRetry<T>(
    path,
    {
      method,
      headers: { "Content-Type": "application/json", ...(opts.headers ?? {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
    },
    opts,
  );
}
