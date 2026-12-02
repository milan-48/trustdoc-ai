import { apiRequest } from "@/services/apiClient";

export function getOllamaStatus() {
  // Model availability can change while the app is open (e.g. Ollama restarted), so never cache.
  return apiRequest("/api/ollama/status", { cache: "no-store" });
}
