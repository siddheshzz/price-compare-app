import { ENDPOINTS } from "../lib/constants";
import type { Product } from "../types";
import { getJson, type GetOptions } from "./client";

export const getCatalogue = (opts?: GetOptions) => getJson<Product[]>(ENDPOINTS.catalogue, opts);
