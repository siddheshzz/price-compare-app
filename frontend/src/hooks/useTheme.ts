import { useCallback, useEffect, useState } from "react";

export type Theme = "light" | "dark";
const KEY = "price-compare-theme";

/** Saved choice, else the OS preference. Storage may throw (private mode). */
export function initialTheme(): Theme {
  try {
    const saved = window.localStorage.getItem(KEY);
    if (saved === "light" || saved === "dark") return saved;
  } catch {
    /* ignore */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(() => {
    const t = (document.documentElement.dataset.theme as Theme) || initialTheme();
    applyTheme(t);
    return t;
  });
  useEffect(() => applyTheme(theme), [theme]);
  const toggle = useCallback(() => {
    setTheme((cur) => {
      const next = cur === "dark" ? "light" : "dark";
      try {
        window.localStorage.setItem(KEY, next);
      } catch {
        /* memory only */
      }
      return next;
    });
  }, []);
  return { theme, toggle };
}
