import { useEffect, useState } from "react";
import { getHistory } from "../api/prices";
import type { HistorySeries } from "../types";

export function useHistory(variantId: number | null, colour: string, version = 0) {
  const [series, setSeries] = useState<HistorySeries[]>([]);
  useEffect(() => {
    if (variantId == null) { setSeries([]); return; }
    getHistory(variantId, colour).then(setSeries).catch(() => setSeries([]));
  }, [variantId, colour, version]);
  return series;
}
