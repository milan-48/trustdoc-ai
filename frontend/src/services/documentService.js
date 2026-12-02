import { apiRequest } from "@/services/apiClient";

// Indexing status changes after every indexing run, so responses are never cached.
export function getDocuments() {
  return apiRequest("/api/documents", { cache: "no-store" });
}

export function indexDocuments() {
  return apiRequest("/api/documents/index", { method: "POST" });
}

export function getDocumentChunks(documentId) {
  return apiRequest(`/api/documents/${encodeURIComponent(documentId)}/chunks`, {
    cache: "no-store",
  });
}

// Renders the cited PDF pages with the passage highlighted (images come back as data URLs).
export function getSourcePages({ collection, chunkId, sourceId, answer }) {
  return apiRequest("/api/documents/source-pages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ collection, chunk_id: chunkId, source_id: sourceId, answer }),
  });
}
