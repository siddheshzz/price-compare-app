import { ENDPOINTS } from "../lib/constants";
import type { AdminListing, AdminProduct, NewProduct } from "../types";
import { getJson, sendJson } from "./client";

const auth = (key: string) => ({ headers: { "X-Admin-Key": key } });

export const checkKey = (key: string) => getJson<{ ok: boolean }>(ENDPOINTS.admin.check, auth(key));

export const listProducts = (key: string) =>
  getJson<AdminProduct[]>(ENDPOINTS.admin.products, auth(key));

export const addProduct = (key: string, product: NewProduct) =>
  sendJson<AdminProduct & { created: boolean }>("POST", ENDPOINTS.admin.products, product, auth(key));

export const searchAgain = (key: string, productId: number) =>
  sendJson<{ id: number }>("POST", ENDPOINTS.admin.discover(productId), undefined, auth(key));

export const reviewQueue = (key: string) =>
  getJson<AdminListing[]>(ENDPOINTS.admin.review, auth(key));

export const productListings = (key: string, productId: number) =>
  getJson<AdminListing[]>(ENDPOINTS.admin.productListings(productId), auth(key));

export const approveListing = (key: string, listingId: number) =>
  sendJson<{ id: number }>("POST", ENDPOINTS.admin.approve(listingId), undefined, auth(key));

export const rejectListing = (key: string, listingId: number) =>
  sendJson<{ id: number }>("POST", ENDPOINTS.admin.reject(listingId), undefined, auth(key));
