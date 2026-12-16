import { useCallback, useEffect, useState } from "react";
import { getCatalogue } from "../api/catalogue";
import type { Product } from "../types";

/** loading → (waking, if the backend is cold) → ready | error */
export type LoadState = "loading" | "waking" | "ready" | "error";

const SLOW_MS = 3000; // a first response slower than this is treated as a cold start

export function useCatalogue() {
  const [catalogue, setCatalogue] = useState<Product[]>([]);
  const [state, setState] = useState<LoadState>("loading");
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState("loading");
    setError(null);
    const slow = setTimeout(() => {
      if (!cancelled) setState((s) => (s === "loading" ? "waking" : s));
    }, SLOW_MS);

    getCatalogue({ onRetry: () => { if (!cancelled) setState("waking"); } })
      .then((data) => {
        if (cancelled) return;
        setCatalogue(data);
        setState("ready");
      })
      .catch((e) => {
        if (cancelled) return;
        setState("error");
        setError(
          import.meta.env.DEV
            ? `Backend unreachable (${e}). Start the stack with: docker compose up -d — ` +
                `or locally: cd backend && uvicorn app.main:app --port 8000`
            : "The server didn't respond. Please try again in a moment.",
        );
      })
      .finally(() => clearTimeout(slow));

    return () => {
      cancelled = true;
      clearTimeout(slow);
    };
  }, [attempt]);

  /** Silent re-fetch (no loading state), e.g. to poll a product's search status. */
  const reload = useCallback(() => {
    getCatalogue().then(setCatalogue).catch(() => { /* keep showing the last good data */ });
  }, []);

  return { catalogue, state, error, retry: () => setAttempt((n) => n + 1), reload };
}
