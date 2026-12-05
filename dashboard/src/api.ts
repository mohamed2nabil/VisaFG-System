import type { Overview, RequestDetail } from "./types";

async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { credentials: "same-origin" });
  if (response.status === 401) {
    throw new Error("NOT_AUTHENTICATED");
  }
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export function fetchOverview(): Promise<Overview> {
  return fetchJson<Overview>("/api/v1/dashboard/overview");
}

export function fetchRequestDetail(requestId: string): Promise<RequestDetail> {
  return fetchJson<RequestDetail>(`/api/v1/dashboard/requests/${requestId}`);
}
