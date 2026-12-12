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
  compare: (variantId: number, colour?: string) =>
    `/compare?variant_id=${variantId}${colour ? `&colour=${encodeURIComponent(colour)}` : ""}`,
  colours: (variantId: number) => `/compare/colours?variant_id=${variantId}`,
  history: (variantId: number, colour?: string) =>
    `/history?variant_id=${variantId}${colour ? `&colour=${encodeURIComponent(colour)}` : ""}`,
} as const;
