"use client";

import { Alert, Button, Descriptions, Flex, Spin, Table, Tag, Typography } from "antd";
import { useState } from "react";

import { useChat } from "@/components/ChatProvider";
import DocumentChunksDrawer from "@/components/DocumentChunksDrawer";
import { useDocuments } from "@/hooks/useDocuments";
import { ApiError } from "@/services/apiClient";
import { indexDocuments } from "@/services/documentService";

function IndexResult({ result }) {
  const { data } = result;
  const items = [
    { key: "documents", label: "Indexed documents", children: data.indexed_documents },
    { key: "chunks", label: "Indexed chunks", children: data.indexed_chunks },
    {
      key: "dimensions",
      label: "Embedding dimensions",
      children: `${data.embedding_dimensions ?? "–"} (${data.embedding_model})`,
    },
    {
      key: "chunking",
      label: "Chunk size / overlap (characters)",
      children: `${data.chunk_size} / ${data.chunk_overlap}`,
    },
    {
      key: "longest",
      label: "Longest embedded text (characters)",
      children: data.max_embedding_chars ?? "–",
    },
    { key: "time", label: "Total indexing time", children: `${data.total_time_ms} ms` },
    { key: "extraction", label: "LLM metadata extraction time", children: `${data.extraction_time_ms} ms` },
    { key: "embedding", label: "Embedding time", children: `${data.embedding_time_ms} ms` },
    {
      key: "failed",
      label: "Failed documents",
      children: data.failed_documents.length
        ? data.failed_documents.map((item) => `${item.filename}: ${item.error}`).join("; ")
        : "None",
    },
    {
      key: "warnings",
      label: "Uncertainties reported",
      children: data.warnings.length ? (
        <ul className="warning-list">
          {data.warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      ) : (
        "None"
      ),
    },
  ];

  return (
    <Alert
      type={data.failed_documents.length || data.warnings.length ? "warning" : "success"}
      title={result.message}
      description={<Descriptions column={1} size="small" items={items} />}
      showIcon
    />
  );
}

const STATUS_COLORS = { applied: "success", no_change: "default", not_applied: "warning", pending: "default" };

// What the LLM extracted from an amendment, and whether each instruction could be applied.
function ExtractedDetails({ record }) {
  return (
    <Flex vertical gap="small">
      {record.instructions.map((instruction) => (
        <div key={instruction.instruction}>
          Instruction {instruction.instruction}: {instruction.description}{" "}
          <Tag color={STATUS_COLORS[instruction.status]}>{instruction.status.replace("_", " ")}</Tag>
          {instruction.note && (
            <Typography.Text type="secondary" className="small-note">
              {instruction.note}
            </Typography.Text>
          )}
        </div>
      ))}
      {record.warnings.map((warning) => (
        <Alert key={warning} type="warning" showIcon title={warning} />
      ))}
    </Flex>
  );
}

export default function DocumentsTable() {
  const { requestStatus, data, message, reload } = useDocuments();
  const { options } = useChat();
  const [indexing, setIndexing] = useState(false);
  const [indexResult, setIndexResult] = useState(null);
  const [indexError, setIndexError] = useState(null);
  const [selectedDocument, setSelectedDocument] = useState(null);

  async function handleIndex() {
    setIndexing(true);
    setIndexError(null);
    setIndexResult(null);
    try {
      setIndexResult(await indexDocuments());
    } catch (error) {
      setIndexError(error instanceof ApiError ? error.message : "Indexing failed");
    } finally {
      setIndexing(false);
      reload();
      // Indexing rebuilds the revisions offered on the chat page.
      options.reload();
    }
  }

  if (requestStatus === "loading") {
    return <Spin description={message} />;
  }

  if (requestStatus === "error") {
    return <Alert type="error" title="Documents unavailable" description={message} showIcon />;
  }

  const columns = [
    {
      title: "Document",
      dataIndex: "filename",
      key: "filename",
      render: (filename, record) => (
        <Button type="link" onClick={() => setSelectedDocument(record)} className="document-link">
          {filename}
        </Button>
      ),
    },
    { title: "Order", dataIndex: "version", key: "version", render: (value) => value ?? "–" },
    { title: "Type", dataIndex: "document_type", key: "document_type", render: (value) => value ?? "–" },
    { title: "Signed", dataIndex: "signed_date", key: "signed_date", render: (value) => value ?? "–" },
    {
      title: "Effective",
      dataIndex: "effective_date",
      key: "effective_date",
      // A missing effective date means the document does not state one; it is not guessed.
      render: (value, record) => (record.indexing_status === "indexed" ? (value ?? "Not stated") : "–"),
    },
    {
      title: "Changes",
      dataIndex: "amended_document_id",
      key: "amended_document_id",
      // The agreement an amendment or restatement names, matched by its date to a document here.
      render: (value, record) =>
        value
          ? (data.find((item) => item.document_id === value)?.filename ?? value)
          : (record.amended_agreement_date ?? "–"),
    },
    { title: "Chunks", dataIndex: "chunk_count", key: "chunk_count" },
    {
      title: "Status",
      dataIndex: "indexing_status",
      key: "indexing_status",
      render: (status) =>
        status === "indexed" ? <Tag color="success">Indexed</Tag> : <Tag>Not indexed</Tag>,
    },
  ];

  return (
    <Flex vertical gap="middle">
      <Flex justify="space-between" align="center" wrap gap="small">
        <span>
          Type, title, dates, relationships and amendment instructions are extracted from each PDF by
          the local LLM during indexing and checked against the text. Order is the signing-date order
          in this dataset; the latest document is not necessarily the agreement currently in force.
        </span>
        <Button type="primary" onClick={handleIndex} loading={indexing}>
          Index Documents
        </Button>
      </Flex>
      {indexError && <Alert type="error" title="Indexing failed" description={indexError} showIcon />}
      {indexResult && <IndexResult result={indexResult} />}
      <Table
        rowKey="document_id"
        columns={columns}
        dataSource={data}
        pagination={false}
        size="small"
        expandable={{
          expandedRowRender: (record) => <ExtractedDetails record={record} />,
          rowExpandable: (record) => record.instructions.length > 0 || record.warnings.length > 0,
        }}
        scroll={{ x: true }}
      />
      <DocumentChunksDrawer
        document={selectedDocument}
        onClose={() => setSelectedDocument(null)}
      />
    </Flex>
  );
}
