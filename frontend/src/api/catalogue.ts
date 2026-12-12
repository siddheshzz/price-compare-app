import { ENDPOINTS } from "../lib/constants";
import type { Product } from "../types";
import { getJson } from "./client";

export const getCatalogue = () => getJson<Product[]>(ENDPOINTS.catalogue);
