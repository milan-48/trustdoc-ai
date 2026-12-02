import { AntdRegistry } from "@ant-design/nextjs-registry";

import AppShell from "@/components/AppShell";

import "./globals.css";

export const metadata = {
  title: "TrustDoc AI",
  description: "Version-Aware RAG Assistant for Trust Documents",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        {/* Collects Ant Design styles during server rendering to avoid unstyled flashes. */}
        <AntdRegistry>
          <AppShell>{children}</AppShell>
        </AntdRegistry>
      </body>
    </html>
  );
}
