"use client";

import { Alert, Spin } from "antd";

import { useBackendHealth } from "@/hooks/useBackendHealth";

export default function BackendStatus() {
  const { status, message } = useBackendHealth();

  if (status === "loading") {
    return <Spin description={message} />;
  }

  return (
    <Alert
      type={status === "connected" ? "success" : "error"}
      title={status === "connected" ? "Backend connected" : "Backend unavailable"}
      description={message}
      showIcon
    />
  );
}
