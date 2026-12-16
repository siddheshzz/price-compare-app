import { ENDPOINTS } from "../lib/constants";
import type { CompareRow, CoverageRow, HistorySeries } from "../types";
import { getJson } from "./client";

export const getCompare = (variantId: number, colour?: string) =>
  getJson<CompareRow[]>(ENDPOINTS.compare(variantId, colour || undefined));

export const getColours = (variantId: number) => getJson<string[]>(ENDPOINTS.colours(variantId));

export const getHistory = (variantId: number, colour?: string) =>
  getJson<{ series: HistorySeries[] }>(ENDPOINTS.history(variantId, colour || undefined))
    .then((d) => d.series);

export const getCoverage = (variantId: number) =>
  getJson<CoverageRow[]>(ENDPOINTS.coverage(variantId));
