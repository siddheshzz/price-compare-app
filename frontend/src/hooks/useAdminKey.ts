import { useCallback, useState } from "react";

const STORAGE_KEY = "price-compare-admin-key";

/** Admin key kept for this browser tab only (sessionStorage), never in the URL.
 * Storage can throw (private mode, sandboxed previews): fall back to memory. */
function read(): string {
  try {
    return window.sessionStorage.getItem(STORAGE_KEY) ?? "";
  } catch {
    return "";
  }
}

export function useAdminKey() {
  const [key, setKeyState] = useState<string>(read);
  const setKey = useCallback((value: string) => {
    setKeyState(value);
    try {
      if (value) window.sessionStorage.setItem(STORAGE_KEY, value);
      else window.sessionStorage.removeItem(STORAGE_KEY);
    } catch {
      /* memory only */
    }
  }, []);
  return { key, setKey };
}
