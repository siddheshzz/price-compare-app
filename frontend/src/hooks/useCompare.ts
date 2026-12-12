import { useCallback, useEffect, useState } from "react";
import { getCompare } from "../api/prices";
import type { CompareRow } from "../types";

export function useCompare(variantId: number | null, colour = "") {
  const [rows, setRows] = useState<CompareRow[]>([]);

  const reload = useCallback(async () => {
    if (variantId == null) { setRows([]); return; }
    setRows(await getCompare(variantId, colour));
  }, [variantId, colour]);

  useEffect(() => { reload().catch(() => setRows([])); }, [reload]);
  return { rows, reload };
}
