import { apiRequest } from "@/services/apiClient";

export function getHealth() {
  // Health must reflect the live backend state, never a cached result.
  return apiRequest("/api/health", { cache: "no-store" });
}
