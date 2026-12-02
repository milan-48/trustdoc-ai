"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getSourcePages } from "@/services/documentService";

// requestStatus is one of: "idle" | "loading" | "success" | "error"
// chunkId is null while no source is open.
export function useSourcePages(collection, chunkId, sourceId, answer) {
  const key = chunkId ? `${collection}|${chunkId}|${sourceId}` : null;
  const [state, setState] = useState({ key: null, requestStatus: "idle", data: null, message: "" });

  useEffect(() => {
    if (!chunkId) return;
    let isActive = true;

    getSourcePages({ collection, chunkId, sourceId, answer })
      .then((response) => {
        if (isActive) setState({ key, requestStatus: "success", data: response.data, message: "" });
      })
      .catch((error) => {
        if (!isActive) return;
        setState({
          key,
          requestStatus: "error",
          data: null,
          message: error instanceof ApiError ? error.message : "Unable to load the source pages",
        });
      });

    // Ignore a late response when another source is opened before this one loads.
    return () => {
      isActive = false;
    };
  }, [key, collection, chunkId, sourceId, answer]);

  if (key && state.key !== key) {
    return { requestStatus: "loading", data: null, message: "" };
  }
  return state;
}
