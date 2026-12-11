import type { Product, StoreRow } from "../types";
import { ENDPOINTS } from "../lib/constants";
import { getJson } from "./client";

export const getCatalogue = () => getJson<Product[]>(ENDPOINTS.catalogue);
export const getStores = () => getJson<StoreRow[]>(ENDPOINTS.stores);
