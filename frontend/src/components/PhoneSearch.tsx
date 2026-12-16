import { useEffect, useId, useMemo, useRef, useState } from "react";
import { ApiError } from "../api/client";
import { requestPhone } from "../api/requests";
import { RequestStatus } from "../lib/constants";
import { productName, storageLabel, variantLabel } from "../lib/format";
import { parseSizes, suggest, type Suggestion } from "../lib/searchPhones";
import type { Product, RequestResult } from "../types";

interface Props {
  catalogue: Product[];
  onPick: (product: Product, variantId: number | null) => void;
  onAdded: () => void; // a request just added a phone: reload the catalogue
}

function requestMessage(r: RequestResult): string {
  const name = `${productName(r.brand, r.model)}${r.storage_gb ? ` ${variantLabel(r.ram_gb, r.storage_gb)}` : ""}`;
  switch (r.status) {
    case RequestStatus.ADDED:
      return `${name} is added — searching stores now. Prices appear in a few minutes.`;
    case RequestStatus.EXISTS:
      return `${name} is already listed — pick it from the suggestions.`;
    case RequestStatus.ALREADY_REQUESTED:
      return `You've already asked for ${name} (${r.count} of ${r.threshold} people so far).`;
    default:
      return `Thanks — ${r.count} of ${r.threshold} people have asked for ${name}. ` +
        `We add a phone once ${r.threshold} different people ask.`;
  }
}

/** Search the catalogue by model, RAM and storage; ask for a missing phone. */
export function PhoneSearch({ catalogue, onPick, onAdded }: Props) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const listId = useId();
  const boxRef = useRef<HTMLDivElement>(null);

  const results = useMemo(() => suggest(catalogue, query), [catalogue, query]);
  const sizes = useMemo(() => parseSizes(query), [query]);
  const typed = query.trim().length >= 2;
  // Offer a request when nothing matches, or the phone exists but not in the asked size.
  const canRequest = typed && (results.length === 0
    || (sizes.storageGb != null && results.every((r) => r.variant?.storage_gb !== sizes.storageGb)));

  useEffect(() => {
    const close = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  function pick(s: Suggestion) {
    onPick(s.product, s.variant?.id ?? null);
    setQuery("");
    setOpen(false);
    setMessage(null);
  }

  async function ask() {
    setBusy(true);
    setError(null);
    try {
      const r = await requestPhone(query.trim());
      setMessage(requestMessage(r));
      if (r.status === RequestStatus.ADDED) onAdded();
      setOpen(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Couldn't reach the server. Try again.");
    } finally {
      setBusy(false);
    }
  }

  function onKey(e: React.KeyboardEvent) {
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((i) => Math.min(i + 1, results.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((i) => Math.max(i - 1, 0)); }
    else if (e.key === "Enter") {
      e.preventDefault();
      if (results[active]) pick(results[active]);
      else if (canRequest && !busy) ask();
    } else if (e.key === "Escape") setOpen(false);
  }

  return (
    <div className="search" ref={boxRef}>
      <label className="sr-only" htmlFor={`${listId}-input`}>Search phones</label>
      <input
        id={`${listId}-input`}
        className="search-input"
        type="search"
        placeholder="Search a phone, e.g. Pixel 10 12GB 256GB"
        value={query}
        autoComplete="off"
        role="combobox"
        aria-expanded={open && typed}
        aria-controls={listId}
        aria-activedescendant={open && results[active] ? `${listId}-${active}` : undefined}
        onChange={(e) => { setQuery(e.target.value); setOpen(true); setActive(0); setError(null); }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKey}
      />
      {open && typed && (
        <ul className="search-results" id={listId} role="listbox">
          {results.map((s, i) => (
            <li key={`${s.product.id}-${s.variant?.id ?? "none"}`} id={`${listId}-${i}`} role="option"
                aria-selected={i === active} className={i === active ? "active" : ""}
                onMouseEnter={() => setActive(i)} onMouseDown={(e) => { e.preventDefault(); pick(s); }}>
              <span className="search-name">{productName(s.product.brand, s.product.model)}</span>
              <span className="search-size">{s.label}</span>
            </li>
          ))}
          {results.length === 0 && (
            <li className="search-empty">No phone matches “{query.trim()}”.</li>
          )}
          {canRequest && (
            <li className="search-request">
              <button type="button" className="btn" disabled={busy}
                      onMouseDown={(e) => e.preventDefault()} onClick={ask}>
                {busy ? "Sending…" : `Ask us to add “${query.trim()}”`}
              </button>
              <span className="hint">
                Added automatically once 3 people ask
                {sizes.storageGb ? ` (${storageLabel(sizes.storageGb)})` : ""}.
              </span>
            </li>
          )}
        </ul>
      )}
      {message && <p className="notice-ok search-msg" role="status">{message}</p>}
      {error && <p className="error search-msg" role="alert">{error}</p>}
    </div>
  );
}
