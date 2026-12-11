import { useCallback, useEffect, useState } from "react";
import { getConsensus, getSubmissions } from "../api/community";
import type { ConsensusRow, SubmissionRow } from "../types";

export function useCommunity(variantId: number | null, enabled: boolean) {
  const [consensus, setConsensus] = useState<ConsensusRow[]>([]);
  const [subs, setSubs] = useState<SubmissionRow[]>([]);

  const reload = useCallback(async () => {
    if (variantId == null) return;
    setConsensus(await getConsensus(variantId));
    setSubs(await getSubmissions(variantId));
  }, [variantId]);

  useEffect(() => {
    if (enabled) reload().catch(() => {});
  }, [enabled, reload]);

  return { consensus, subs, reload };
}
