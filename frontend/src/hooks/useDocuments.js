"use client";

import { useCallback, useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getDocuments } from "@/services/documentService";

// requestStatus is one of: "loading" | "success" | "error"
export function useDocuments() {
  const [state, setState] = useState({
    requestStatus: "loading",
    data: [],
    message: "Loading documents...",
  });
  // Incrementing this re-runs the effect, e.g. to refresh chunk counts after indexing.
  const [reloadCount, setReloadCount] = useState(0);

  useEffect(() => {
    let isActive = true;

    getDocuments()
      .then((response) => {
        if (!isActive) return;
        setState({ requestStatus: "success", data: response.data, message: response.message });
      })
      .catch((error) => {
        if (!isActive) return;
        setState({
          requestStatus: "error",
          data: [],
          message: error instanceof ApiError ? error.message : "Unable to load documents",
        });
      });

    return () => {
      isActive = false;
    };
  }, [reloadCount]);

  const reload = useCallback(() => setReloadCount((count) => count + 1), []);

  return { ...state, reload };
}
