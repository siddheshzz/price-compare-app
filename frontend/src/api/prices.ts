import type { CompareRow } from "../types";
import { ENDPOINTS } from "../lib/constants";
import { getJson, postJson } from "./client";

export const getCompare = (variantId: number) =>
  getJson<CompareRow[]>(ENDPOINTS.compare(variantId));

export const discoverAmazon = (query: string) =>
  postJson<Record<string, unknown>>(ENDPOINTS.discoverAmazon, { query });

export const discoverFlipkart = (query: string) =>
  postJson<Record<string, unknown>>(ENDPOINTS.discoverFlipkart, { query });

export const refreshNow = () => postJson<Record<string, unknown>>(ENDPOINTS.refreshNow);
