import { useEffect, useState } from "react";
import { getCoverage } from "../api/prices";
import type { CoverageRow } from "../types";

/** Stores with no price for this variant + why. `version` re-fetches (polling). */
export function useCoverage(variantId: number | null, version = 0) {
  const [rows, setRows] = useState<CoverageRow[]>([]);
  useEffect(() => {
    if (variantId == null) { setRows([]); return; }
    getCoverage(variantId).then(setRows).catch(() => setRows([]));
  }, [variantId, version]);
  return rows;
}
