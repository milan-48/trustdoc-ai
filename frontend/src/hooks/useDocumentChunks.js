"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getDocumentChunks } from "@/services/documentService";

// requestStatus is one of: "idle" | "loading" | "success" | "error"
export function useDocumentChunks(documentId) {
  const [state, setState] = useState({
    documentId: null,
    requestStatus: "idle",
    data: null,
    message: "",
  });

  useEffect(() => {
    if (!documentId) return;
    let isActive = true;

    getDocumentChunks(documentId)
      .then((response) => {
        if (!isActive) return;
        setState({
          documentId,
          requestStatus: "success",
          data: response.data,
          message: response.message,
        });
      })
      .catch((error) => {
        if (!isActive) return;
        setState({
          documentId,
          requestStatus: "error",
          data: null,
          message: error instanceof ApiError ? error.message : "Unable to load chunks",
        });
      });

    // Ignore a late response when another document is opened before this one loads.
    return () => {
      isActive = false;
    };
  }, [documentId]);

  // Results for a previously opened document are not shown while the new one loads.
  if (documentId && state.documentId !== documentId) {
    return { requestStatus: "loading", data: null, message: "Loading chunks..." };
  }
  return state;
}
