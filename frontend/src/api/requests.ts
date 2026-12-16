import { ENDPOINTS } from "../lib/constants";
import type { RequestResult, RequestSummary } from "../types";
import { getJson, sendJson } from "./client";

/** Ask for a phone that is not listed (counted once per person). */
export const requestPhone = (query: string) =>
  sendJson<RequestResult>("POST", ENDPOINTS.requests, { query });

export const listRequests = (key: string) =>
  getJson<RequestSummary[]>(ENDPOINTS.admin.requests, { headers: { "X-Admin-Key": key } });
