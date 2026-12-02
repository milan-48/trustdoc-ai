import { Flex } from "antd";

import BackendStatus from "@/components/BackendStatus";
import OllamaStatus from "@/components/OllamaStatus";
import PageHeader from "@/components/PageHeader";

export const metadata = {
  title: "Status – TrustDoc AI",
};

export default function StatusPage() {
  return (
    <main className="page-container">
      <Flex vertical gap="large">
        <PageHeader title="Status" subtitle="Backend and local Ollama connection" />
        <BackendStatus />
        <OllamaStatus />
      </Flex>
    </main>
  );
}
