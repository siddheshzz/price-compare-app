import { useEffect, useState } from "react";
import { getColours } from "../api/prices";

export function useColours(variantId: number | null, version = 0) {
  const [colours, setColours] = useState<string[]>([]);
  useEffect(() => {
    if (variantId == null) { setColours([]); return; }
    getColours(variantId).then(setColours).catch(() => setColours([]));
  }, [variantId, version]);
  return colours;
}
