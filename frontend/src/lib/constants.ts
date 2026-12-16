/**
 * Canonical values mirrored from backend `domain/constants.py`.
 * Components must use these instead of hardcoding status strings or paths.
 */
export const ReadingStatus = {
  ACCEPTED: "accepted",
  FLAGGED: "flagged",
  REJECTED: "rejected",
  OUT_OF_STOCK: "out_of_stock",
  UNAVAILABLE: "unavailable",
} as const;

/** Mirrors backend domain/constants.py DiscoveryState. */
export const DiscoveryState = {
  QUEUED: "queued",
  RUNNING: "running",
  DONE: "done",
  FAILED: "failed",
} as const;

/** Mirrors backend ListingMatch. */
export const ListingMatch = {
  AUTO_APPROVED: "auto_approved",
  PENDING_REVIEW: "pending_review",
  APPROVED: "approved",
  REJECTED: "rejected",
} as const;

/** Mirrors backend RequestStatus. */
export const RequestStatus = {
  RECORDED: "recorded",
  ALREADY_REQUESTED: "already_requested",
  ADDED: "added",
  EXISTS: "exists",
} as const;

/** Mirrors backend CoverageReason, with the text shown to users. */
export const COVERAGE_LABELS: Record<string, string> = {
  not_supported: "Not supported — blocks automated price checks",
  not_searched: "Not searched yet",
  not_found: "Not found on this store",
  in_review: "Found — waiting for verification",
  no_recent_price: "No recent price",
};

export const ENDPOINTS = {
  catalogue: "/catalogue",
  compare: (variantId: number, colour?: string) =>
    `/compare?variant_id=${variantId}${colour ? `&colour=${encodeURIComponent(colour)}` : ""}`,
  colours: (variantId: number) => `/compare/colours?variant_id=${variantId}`,
  coverage: (variantId: number) => `/compare/coverage?variant_id=${variantId}`,
  requests: "/requests",
  admin: {
    check: "/admin/check",
    requests: "/admin/requests",
    products: "/admin/products",
    discover: (productId: number) => `/admin/products/${productId}/discover`,
    productListings: (productId: number) => `/admin/products/${productId}/listings`,
    review: "/admin/review",
    approve: (listingId: number) => `/admin/listings/${listingId}/approve`,
    reject: (listingId: number) => `/admin/listings/${listingId}/reject`,
  },
  history: (variantId: number, colour?: string) =>
    `/history?variant_id=${variantId}${colour ? `&colour=${encodeURIComponent(colour)}` : ""}`,
} as const;
