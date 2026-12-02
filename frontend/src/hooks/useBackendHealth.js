"use client";

import { useEffect, useState } from "react";

import { ApiError } from "@/services/apiClient";
import { getHealth } from "@/services/healthService";

// status is one of: "loading" | "connected" | "error"
export function useBackendHealth() {
  const [health, setHealth] = useState({
    status: "loading",
    message: "Checking backend connection...",
  });

  useEffect(() => {
    let isActive = true;

    getHealth()
      .then((response) => {
        if (!isActive) return;
        setHealth({ status: "connected", message: response.message });
      })
      .catch((error) => {
        if (!isActive) return;
        setHealth({
          status: "error",
          message: error instanceof ApiError ? error.message : "Unable to reach the backend",
        });
      });

    // Ignore late responses after unmount (and React Strict Mode's double effect run).
    return () => {
      isActive = false;
    };
  }, []);

  return health;
}
