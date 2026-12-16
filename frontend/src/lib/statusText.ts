import { ReadingStatus } from "./constants";
import { timeAgo } from "./format";
import type { CompareRow } from "../types";

/** Validation reasons (backend wording) -> plain language for shoppers. */
const REASONS: [RegExp, string][] = [
  [/changed >15%/i, "the price moved more than 15% since our last confirmed check"],
  [/seller not identified/i, "the seller isn't shown on the page"],
  [/above MRP/i, "the price is higher than the MRP"],
  [/below reference/i, "the price is far below the usual price"],
  [/above reference/i, "the price is above the usual price"],
  [/price <= 0/i, "the page showed an invalid price"],
  [/accessory/i, "it's an accessory, not the phone"],
  [/condition is not new/i, "it's a refurbished or used unit"],
  [/look-alike|wrong model|no known model/i, "it's a different model"],
  [/storage/i, "the storage size is different"],
  [/RAM mismatch/i, "the RAM is different"],
  [/colour mismatch/i, "the colour is different"],
  [/brand mismatch/i, "it's a different brand"],
];

export function friendlyReasons(reason: string | null): string {
  if (!reason) return "";
  const out = reason
    .split(";")
    .map((part) => REASONS.find(([re]) => re.test(part))?.[1])
    .filter((x): x is string => !!x);
  return Array.from(new Set(out)).join("; ");
}

export interface RowExplanation {
  label: string | null; // short tag next to the price
  detail: string | null; // one sentence for the row's second line / tooltip
}

/** What a comparison row's status means, in shopper language. */
export function explainRow(r: CompareRow): RowExplanation {
  const why = friendlyReasons(r.reason);
  switch (r.status) {
    case ReadingStatus.OUT_OF_STOCK:
      return { label: "Out of stock", detail: "The store shows this phone as out of stock." };
    case ReadingStatus.UNAVAILABLE:
      return r.in_stock === false
        ? { label: "Out of stock", detail: "The store shows this phone as out of stock." }
        : {
            label: "Price not shown",
            detail:
              "The store page had no price when we checked — usually out of stock, " +
              "'coming soon' or 'notify me'.",
          };
    case ReadingStatus.FLAGGED:
      return {
        label: "Not confirmed",
        detail: `Shown but not trusted yet${why ? `: ${why}` : ""}. Check the store before buying.`,
      };
    case ReadingStatus.REJECTED:
      return { label: "Wrong listing", detail: `Not this phone${why ? `: ${why}` : ""}.` };
    default:
      if (!r.stale) return { label: null, detail: null };
      return {
        label: "Stale",
        detail: `Last confirmed ${timeAgo(r.observed_at)} — the price may have changed.` +
          (r.store_check_failed
            ? " Our latest automatic check couldn't read this store (it blocks automated checks or changed its page)."
            : ""),
      };
  }
}
