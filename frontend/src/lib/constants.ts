/**
 * Canonical values mirrored from backend `domain/constants.py`.
 * Components/hooks must use these instead of hardcoding status/source
 * strings or endpoint paths. (Human-facing copy in JSX is presentation
 * text, not domain data.)
 */
export const SourceType = {
  PUBLIC_API: "public_api",
  HTML: "html",
  BROWSER: "browser",
  COMMUNITY: "community",
  MANUAL_TEST: "manual_test",
} as const;
export type SourceTypeValue = (typeof SourceType)[keyof typeof SourceType];

export const SOURCE_LABELS: Record<string, string> = {
  [SourceType.PUBLIC_API]: "API",
  [SourceType.BROWSER]: "Browser",
  [SourceType.COMMUNITY]: "Community",
  [SourceType.HTML]: "HTML",
  [SourceType.MANUAL_TEST]: "Test data",
};

export const ReadingStatus = {
  ACCEPTED: "accepted",
  FLAGGED: "flagged",
  REJECTED: "rejected",
  OUT_OF_STOCK: "out_of_stock",
  UNAVAILABLE: "unavailable",
} as const;

export const ConsensusOutcome = {
  OK: "ok",
  DISPUTED: "disputed",
  NO_DATA: "no_data",
} as const;

export const StoreName = {
  AMAZON_IN: "Amazon.in",
  FLIPKART: "Flipkart",
  APPLE_INDIA: "Apple India",
  GIRIAS: "Girias",
  VIJAY_SALES: "Vijay Sales",
  ONEPLUS_INDIA: "OnePlus India",
  SANGEETHA_MOBILES: "Sangeetha Mobiles",
  POORVIKA: "Poorvika",
  TATA_CLIQ: "Tata CLiQ",
  BAJAJ_ELECTRONICS: "Bajaj Electronics",
  SAMSUNG_INDIA: "Samsung India",
} as const;

/** Stores with live automated adapters, in display order. */
export const DISCOVERABLE_STORES: string[] = [
  StoreName.AMAZON_IN, StoreName.FLIPKART, StoreName.APPLE_INDIA, StoreName.GIRIAS,
  StoreName.VIJAY_SALES, StoreName.ONEPLUS_INDIA, StoreName.SANGEETHA_MOBILES,
  StoreName.POORVIKA, StoreName.TATA_CLIQ, StoreName.BAJAJ_ELECTRONICS,
  StoreName.SAMSUNG_INDIA,
];

export const COMMUNITY_LABEL = "Community-reported";

export const ENDPOINTS = {
  health: "/health",
  catalogue: "/catalogue",
  stores: "/stores",
  compare: (variantId: number) => `/compare?variant_id=${variantId}`,
  discoverAmazon: "/discover/amazon",
  discoverFlipkart: "/discover/flipkart",
  discover: (storeName: string) => `/discover/${encodeURIComponent(storeName)}`,
  refreshNow: "/automate/refresh-now",
  communityConsensus: (variantId: number) => `/community/consensus?variant_id=${variantId}`,
  communitySubmissions: (variantId: number) => `/community/submissions?variant_id=${variantId}`,
  communitySubmit: "/community/submissions",
} as const;
