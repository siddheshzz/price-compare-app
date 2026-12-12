import { useEffect, useState } from "react";
import { getColours } from "../api/prices";

export function useColours(variantId: number | null) {
  const [colours, setColours] = useState<string[]>([]);
  useEffect(() => {
    if (variantId == null) { setColours([]); return; }
    getColours(variantId).then(setColours).catch(() => setColours([]));
  }, [variantId]);
  return colours;
}
