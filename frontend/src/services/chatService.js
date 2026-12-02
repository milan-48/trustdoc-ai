import { apiRequest } from "@/services/apiClient";

export function askQuestion({ question, mode, revision }) {
  return apiRequest("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, mode, revision }),
  });
}

// Trust name, revisions and example questions come from the backend, which derives the
// revisions from the documents; they change after every indexing run, so never cache.
export function getChatOptions() {
  return apiRequest("/api/chat/options", { cache: "no-store" });
}
