import { useCallback, useEffect, useState } from "react";
import {
  approveListing,
  checkKey,
  listProducts,
  productListings,
  rejectListing,
  reviewQueue,
  searchAgain,
} from "../api/admin";
import { ApiError } from "../api/client";
import { listRequests } from "../api/requests";
import { useAdminKey } from "../hooks/useAdminKey";
import { useAutoRefresh } from "../hooks/useAutoRefresh";
import { useTheme } from "../hooks/useTheme";
import { DiscoveryState } from "../lib/constants";
import { productName, variantLabel } from "../lib/format";
import type { AdminListing, AdminProduct, RequestSummary } from "../types";
import { AddProductForm } from "./AddProductForm";
import { ListingList } from "./ListingList";
import { ThemeToggle } from "./ThemeToggle";

const POLL_MS = 10_000;

const STATE_LABEL: Record<string, string> = {
  [DiscoveryState.QUEUED]: "Waiting to search",
  [DiscoveryState.RUNNING]: "Searching stores…",
  [DiscoveryState.DONE]: "Searched",
  [DiscoveryState.FAILED]: "Search failed",
};

function describe(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 401) return "That key is not right.";
    if (err.status === 503) return "Admin is turned off on the server: set ADMIN_KEY on Render.";
    return err.detail;
  }
  return "Couldn't reach the server. Try again in a moment.";
}

/** /admin: add phones and confirm which store listings are the right product. */
export function AdminPage() {
  const { key, setKey } = useAdminKey();
  const { theme, toggle } = useTheme();
  const [draft, setDraft] = useState("");
  const [unlocked, setUnlocked] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [products, setProducts] = useState<AdminProduct[]>([]);
  const [review, setReview] = useState<AdminListing[]>([]);
  const [requests, setRequests] = useState<RequestSummary[]>([]);
  const [openProduct, setOpenProduct] = useState<number | null>(null);
  const [openListings, setOpenListings] = useState<AdminListing[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async () => {
    if (!key) return;
    try {
      const [p, r, q] = await Promise.all([listProducts(key), reviewQueue(key), listRequests(key)]);
      setProducts(p);
      setReview(r);
      setRequests(q);
      if (openProduct != null) setOpenListings(await productListings(key, openProduct));
    } catch (err) {
      setError(describe(err));
    }
  }, [key, openProduct]);

  // Re-check a key remembered from earlier in this tab.
  useEffect(() => {
    if (!key || unlocked) return;
    setChecking(true);
    checkKey(key)
      .then(() => setUnlocked(true))
      .catch((err) => { setError(describe(err)); setKey(""); })
      .finally(() => setChecking(false));
  }, [key, unlocked, setKey]);

  useEffect(() => { if (unlocked) load(); }, [unlocked, load]);

  // Keep statuses fresh while any product is still being searched.
  const searching = products.some(
    (p) => p.discovery_state === DiscoveryState.QUEUED || p.discovery_state === DiscoveryState.RUNNING,
  );
  useEffect(() => {
    if (!unlocked || !searching) return;
    const t = setInterval(load, POLL_MS);
    return () => clearInterval(t);
  }, [unlocked, searching, load]);

  // New requests / review items show up without a reload.
  useAutoRefresh(load, 60_000, unlocked);

  async function unlock(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.trim()) { setError("Enter the admin key."); return; }
    setError(null);
    setChecking(true);
    try {
      await checkKey(draft.trim());
      setKey(draft.trim());
      setDraft("");
      setUnlocked(true);
    } catch (err) {
      setError(describe(err));
    } finally {
      setChecking(false);
    }
  }

  async function act(id: number, action: "approve" | "reject") {
    setBusyId(id);
    try {
      await (action === "approve" ? approveListing(key, id) : rejectListing(key, id));
      await load();
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusyId(null);
    }
  }

  async function rerun(productId: number) {
    try {
      await searchAgain(key, productId);
      setMessage("Search started — this page updates by itself.");
      await load();
    } catch (err) {
      setError(describe(err));
    }
  }

  async function toggleListings(productId: number) {
    if (openProduct === productId) { setOpenProduct(null); setOpenListings([]); return; }
    setOpenProduct(productId);
    try {
      setOpenListings(await productListings(key, productId));
    } catch (err) {
      setError(describe(err));
    }
  }

  return (
    <div className="app admin">
      <div className="page-head">
        <p className="back"><a href="/">← Back to prices</a></p>
        <ThemeToggle theme={theme} onToggle={toggle} />
      </div>
      <h1>Admin</h1>

      {!unlocked && (
        <form className="admin-form" onSubmit={unlock} noValidate>
          <label className="field">
            <span>Admin key</span>
            <input type="password" value={draft} autoComplete="current-password"
                   onChange={(e) => { setDraft(e.target.value); setError(null); }} />
          </label>
          {error && <p className="field-error" role="alert">{error}</p>}
          <button type="submit" className="btn btn-primary" disabled={checking}>
            {checking ? "Checking…" : "Unlock"}
          </button>
        </form>
      )}

      {unlocked && (
        <>
          <div className="admin-bar">
            <span className="hint">Unlocked for this tab.</span>
            <button type="button" className="btn" onClick={() => { setKey(""); setUnlocked(false); }}>
              Lock
            </button>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {message && <p className="notice-ok" role="status">{message}</p>}

          <section className="admin-section">
            <h2>Add a phone</h2>
            <AddProductForm
              adminKey={key}
              brands={Array.from(new Set(products.map((p) => p.brand)))}
              onAdded={(m) => { setMessage(m); setError(null); load(); }}
            />
          </section>

          <section className="admin-section">
            <h2>Needs review {review.length > 0 && <span className="count">{review.length}</span>}</h2>
            <p className="field-help">
              These store pages look like the phone but something is off (price far from other
              stores, only seen in search results…). They stay hidden until you decide.
            </p>
            <ListingList listings={review} busyId={busyId}
                         onApprove={(id) => act(id, "approve")} onReject={(id) => act(id, "reject")}
                         empty="Nothing to review." />
          </section>

          <section className="admin-section">
            <h2>Requested by users</h2>
            <p className="field-help">
              Phones visitors searched for but couldn't find. One is added automatically once
              enough different people ask for it.
            </p>
            {requests.length === 0 ? <p className="empty">No requests yet.</p> : (
              <ul className="product-list">
                {requests.map((r) => (
                  <li key={`${r.brand}|${r.model}`} className="product-row">
                    <div className="product-main">
                      <strong>{productName(r.brand, r.model)}</strong>
                      <span className="hint">
                        {r.sizes.map((s) => variantLabel(s.ram_gb, s.storage_gb)).join(", ") || "any size"}
                      </span>
                    </div>
                    <div className="product-meta">
                      <span className={`pill ${r.product_id ? "pill-done" : "pill-queued"}`}>
                        {r.product_id ? "Added" : `${r.people} of ${r.threshold} people`}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="admin-section">
            <h2>Phones</h2>
            <ul className="product-list">
              {products.map((p) => (
                <li key={p.id} className="product-row">
                  <div className="product-main">
                    <strong>{productName(p.brand, p.model)}</strong>
                    <span className="hint">
                      {p.variants.length
                        ? p.variants.map((v) => variantLabel(v.ram_gb, v.storage_gb)).join(", ")
                        : "no sizes yet"}
                    </span>
                  </div>
                  <div className="product-meta">
                    <span className={`pill pill-${p.discovery_state ?? "none"}`}>
                      {STATE_LABEL[p.discovery_state ?? ""] ?? "Not searched by the job yet"}
                    </span>
                    <span className="hint">
                      {p.listings.live} live · {p.listings.pending_review} to review ·{" "}
                      {p.listings.rejected} rejected
                    </span>
                  </div>
                  {p.discovery_note && <p className="listing-reasons">{p.discovery_note}</p>}
                  <div className="listing-actions">
                    <button type="button" className="btn" onClick={() => toggleListings(p.id)}>
                      {openProduct === p.id ? "Hide listings" : "Show listings"}
                    </button>
                    <button type="button" className="btn" onClick={() => rerun(p.id)}
                            disabled={p.discovery_state === DiscoveryState.RUNNING}>
                      Search stores again
                    </button>
                  </div>
                  {openProduct === p.id && (
                    <ListingList listings={openListings} busyId={busyId}
                                 onApprove={(id) => act(id, "approve")}
                                 onReject={(id) => act(id, "reject")}
                                 empty="No store listings found yet." />
                  )}
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
