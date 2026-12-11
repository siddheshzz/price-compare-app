import type { ConsensusRow, SubmissionRow } from "../types";
import { ENDPOINTS } from "../lib/constants";
import { getJson, postJson } from "./client";

export const getConsensus = (variantId: number) =>
  getJson<ConsensusRow[]>(ENDPOINTS.communityConsensus(variantId));

export const getSubmissions = (variantId: number) =>
  getJson<SubmissionRow[]>(ENDPOINTS.communitySubmissions(variantId));

export interface CommunityPayload {
  variant_id: number; store_id: number; price: number; contributor: string;
  product_url: string | null; seller: string | null; in_stock: boolean;
}

export const submitCommunity = (body: CommunityPayload) =>
  postJson<{ id: number; status: string; reason: string | null }>(ENDPOINTS.communitySubmit, body);
