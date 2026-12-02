"use client";

import { Alert, Drawer, Empty, Flex, Tag, Typography } from "antd";

import { useDocumentChunks } from "@/hooks/useDocumentChunks";

function formatPages(chunk) {
  return chunk.page_start === chunk.page_end
    ? `PDF p. ${chunk.page_start}`
    : `PDF pp. ${chunk.page_start}–${chunk.page_end}`;
}

function ChunkItem({ chunk }) {
  return (
    <div className="chunk-item">
      <Flex gap="small" wrap align="center">
        <Typography.Text strong>{chunk.section_label}</Typography.Text>
        <Tag>{formatPages(chunk)}</Tag>
      </Flex>
      <Typography.Paragraph className="chunk-text">{chunk.text}</Typography.Paragraph>
      <Typography.Text type="secondary" className="chunk-id">
        {chunk.chunk_id}
      </Typography.Text>
    </div>
  );
}

export default function DocumentChunksDrawer({ document, onClose }) {
  const { requestStatus, data, message } = useDocumentChunks(document?.document_id);

  let content = null;
  if (requestStatus === "error") {
    content = <Alert type="error" title="Chunks unavailable" description={message} showIcon />;
  } else if (requestStatus === "success" && data.chunks.length === 0) {
    content = <Empty description="This document has not been indexed yet" />;
  } else if (requestStatus === "success") {
    content = (
      <Flex vertical gap="middle">
        <Typography.Text type="secondary">{data.chunk_count} indexed chunks</Typography.Text>
        {data.chunks.map((chunk) => (
          <ChunkItem key={chunk.chunk_id} chunk={chunk} />
        ))}
      </Flex>
    );
  }

  return (
    <Drawer
      title={document?.filename}
      open={Boolean(document)}
      onClose={onClose}
      size={720}
      loading={requestStatus === "loading"}
      destroyOnHidden
    >
      {content}
    </Drawer>
  );
}
