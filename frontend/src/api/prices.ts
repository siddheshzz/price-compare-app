import type { CompareRow } from "../types";
import { ENDPOINTS } from "../lib/constants";
import { getJson, postJson } from "./client";

export const getCompare = (variantId: number) =>
  getJson<CompareRow[]>(ENDPOINTS.compare(variantId));

export const discoverAmazon = (query: string) =>
  postJson<Record<string, unknown>>(ENDPOINTS.discoverAmazon, { query });

export const discoverFlipkart = (query: string) =>
  postJson<Record<string, unknown>>(ENDPOINTS.discoverFlipkart, { query });

/** Generic discovery for any registered retailer adapter. */
export const discoverStore = (storeName: string, query: string) =>
  postJson<Record<string, unknown>>(ENDPOINTS.discover(storeName), { query });

export const refreshNow = () => postJson<Record<string, unknown>>(ENDPOINTS.refreshNow);
