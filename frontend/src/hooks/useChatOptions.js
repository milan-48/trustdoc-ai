"use client";

import { useCallback, useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getChatOptions } from "@/services/chatService";

// requestStatus is one of: "loading" | "success" | "error"
export function useChatOptions() {
  const [state, setState] = useState({
    requestStatus: "loading",
    data: null,
    message: "Loading revisions...",
  });
  // Incrementing this re-runs the effect, e.g. after indexing produced new revisions.
  const [reloadCount, setReloadCount] = useState(0);

  useEffect(() => {
    let isActive = true;

    getChatOptions()
      .then((response) => {
        if (!isActive) return;
        setState({ requestStatus: "success", data: response.data, message: response.message });
      })
      .catch((error) => {
        if (!isActive) return;
        setState({
          requestStatus: "error",
          data: null,
          message: error instanceof ApiError ? error.message : "Unable to load revisions",
        });
      });

    return () => {
      isActive = false;
    };
  }, [reloadCount]);

  const reload = useCallback(() => setReloadCount((count) => count + 1), []);

  return { ...state, reload };
}
