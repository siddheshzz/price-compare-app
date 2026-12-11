import type { Product, StoreRow } from "../types";
import { getJson } from "./client";

export const getCatalogue = () => getJson<Product[]>("/catalogue");
export const getStores = () => getJson<StoreRow[]>("/stores");
