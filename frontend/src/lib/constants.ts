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

export const ENDPOINTS = {
  catalogue: "/catalogue",
  compare: (variantId: number) => `/compare?variant_id=${variantId}`,
} as const;
