import type { CompareRow } from "../types";
import { getJson, postJson } from "./client";

export const getCompare = (variantId: number) =>
  getJson<CompareRow[]>(`/compare?variant_id=${variantId}`);

export const discoverAmazon = (query: string) =>
  postJson<Record<string, unknown>>("/discover/amazon", { query });

export const discoverFlipkart = (query: string) =>
  postJson<Record<string, unknown>>("/discover/flipkart", { query });

export const refreshNow = () => postJson<Record<string, unknown>>("/automate/refresh-now");
