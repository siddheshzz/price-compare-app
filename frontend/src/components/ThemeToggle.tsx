import type { Theme } from "../hooks/useTheme";

/** Light/dark switch (the choice is remembered in this browser). */
export function ThemeToggle({ theme, onToggle }: { theme: Theme; onToggle: () => void }) {
  const dark = theme === "dark";
  return (
    <button type="button" className="theme-toggle" onClick={onToggle} aria-pressed={dark}
            aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}>
      <span aria-hidden="true">{dark ? "☀" : "☾"}</span> {dark ? "Light" : "Dark"}
    </button>
  );
}
