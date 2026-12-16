import { useEffect, useRef } from "react";

/** Call `tick` every `ms` while the tab is visible, and right away when the
 * user comes back to the tab. Hidden tabs do not poll (no wasted requests). */
export function useAutoRefresh(tick: () => void, ms: number, enabled = true) {
  const saved = useRef(tick);
  useEffect(() => { saved.current = tick; }, [tick]);
  useEffect(() => {
    if (!enabled) return;
    const run = () => { if (document.visibilityState === "visible") saved.current(); };
    const timer = setInterval(run, ms);
    document.addEventListener("visibilitychange", run);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", run);
    };
  }, [ms, enabled]);
}
