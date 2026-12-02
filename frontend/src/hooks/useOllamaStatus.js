"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getOllamaStatus } from "@/services/ollamaService";

// requestStatus is one of: "loading" | "success" | "error"
export function useOllamaStatus() {
  const [state, setState] = useState({
    requestStatus: "loading",
    data: null,
    message: "Checking Ollama status...",
  });

  useEffect(() => {
    let isActive = true;

    getOllamaStatus()
      .then((response) => {
        if (!isActive) return;
        setState({ requestStatus: "success", data: response.data, message: response.message });
      })
      .catch((error) => {
        if (!isActive) return;
        setState({
          requestStatus: "error",
          data: null,
          message: error instanceof ApiError ? error.message : "Unable to load Ollama status",
        });
      });

    // Ignore late responses after unmount (and React Strict Mode's double effect run).
    return () => {
      isActive = false;
    };
  }, []);

  return state;
}
