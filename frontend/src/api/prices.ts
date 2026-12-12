import { ENDPOINTS } from "../lib/constants";
import type { CompareRow } from "../types";
import { getJson } from "./client";

export const getCompare = (variantId: number) =>
  getJson<CompareRow[]>(ENDPOINTS.compare(variantId));
