"use client";

// Client component because antd compound exports (Typography.Title) are not
// accessible from Server Components across the client boundary.
import { Typography } from "antd";

export default function PageHeader({ title, subtitle }) {
  return (
    <div>
      <Typography.Title level={3} className="page-title">{title}</Typography.Title>
      <Typography.Text type="secondary">{subtitle}</Typography.Text>
    </div>
  );
}
