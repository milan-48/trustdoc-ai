import { Flex } from "antd";

import DocumentsTable from "@/components/DocumentsTable";
import PageHeader from "@/components/PageHeader";

export const metadata = {
  title: "Documents – TrustDoc AI",
};

export default function DocumentsPage() {
  return (
    <main className="page-container">
      <Flex vertical gap="large">
        <PageHeader title="Documents" subtitle="Trust documents, the metadata extracted from them, and their indexed chunks" />
        <DocumentsTable />
      </Flex>
    </main>
  );
}
