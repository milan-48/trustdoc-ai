"use client";

import { Alert, Button, Descriptions, Flex, Tag, Typography } from "antd";

import SourcePassages from "@/components/SourcePassages";

function RetrievedChunk({ chunk, onView }) {
  return (
    <div className="chunk-item">
      <Flex gap="small" wrap align="center">
        <Typography.Text strong>
          #{chunk.rank} {chunk.source_id ? `[${chunk.source_id}] ` : ""}
          {chunk.section_label}
        </Typography.Text>
        {/* A similarity score between embeddings, not a confidence or probability. */}
        <Tag>cosine similarity {chunk.cosine_similarity.toFixed(3)}</Tag>
        {!chunk.included_in_prompt && <Tag color="warning">{chunk.excluded_reason}</Tag>}
        <Button type="link" size="small" className="details-link" onClick={() => onView(chunk)}>
          View highlighted page
        </Button>
      </Flex>
      <SourcePassages provenance={chunk.provenance} />
      <Typography.Paragraph className="chunk-text">{chunk.text}</Typography.Paragraph>
    </div>
  );
}

const STATUS_LABELS = { applied: "applied", no_change: "changes no section", not_applied: "NOT applied", pending: "pending" };

function VersionResolution({ resolution }) {
  const describe = (document) =>
    `${document.filename} (${document.document_type}; signed ${document.signed_date ?? "not stated"}, effective ${document.effective_date ?? "not stated"})`;
  const items = [
    { key: "base", label: "Base document", children: describe(resolution.base_document) },
    ...resolution.applied_amendments.map((amendment) => ({
      key: amendment.document_id,
      label: "Applied amendment",
      children: (
        <div>
          <div>{describe(amendment)}</div>
          {amendment.instructions.map((instruction) => (
            <div key={instruction.instruction}>
              Instruction {instruction.instruction}: {instruction.description} –{" "}
              {STATUS_LABELS[instruction.status]}
            </div>
          ))}
        </div>
      ),
    })),
  ];
  return (
    <Flex vertical gap="small">
      <Descriptions column={1} size="small" bordered items={items} />
      {resolution.warnings.map((warning) => (
        <Alert key={warning} type="warning" showIcon title={warning} />
      ))}
      <Typography.Text type="secondary" className="small-note">
        {resolution.note}
      </Typography.Text>
    </Flex>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <Typography.Text type="secondary" className="small-note">
        {label}
      </Typography.Text>
      <Typography.Text strong>{value}</Typography.Text>
    </div>
  );
}

// Everything behind one answer, kept out of the conversation so the chat stays readable.
export default function RetrievalDetails({ data, onView }) {
  return (
    <Flex vertical gap="large">
      <div className="metric-grid">
        <Metric label="Total" value={`${data.total_response_time_ms} ms`} />
        <Metric label="Retrieval" value={data.retrieval_time_ms != null ? `${data.retrieval_time_ms} ms` : "–"} />
        <Metric label="Generation" value={`${data.generation_time_ms} ms`} />
        <Metric label="Prompt tokens" value={data.prompt_tokens ?? "–"} />
        <Metric label="Output tokens" value={data.output_tokens ?? "–"} />
        <Metric label="Model" value={data.generation_model} />
      </div>

      {data.version_resolution && (
        <Flex vertical gap="small">
          <Typography.Title level={5}>Version resolution</Typography.Title>
          <VersionResolution resolution={data.version_resolution} />
        </Flex>
      )}

      <Flex vertical gap="small">
        <Typography.Title level={5}>
          Retrieved context
          {data.retrieval_collection && (
            <Typography.Text type="secondary" className="title-note">
              {" "}
              {data.retrieved_chunks.length} chunks from {data.retrieval_collection}
            </Typography.Text>
          )}
        </Typography.Title>
        {data.retrieved_chunks.length === 0 ? (
          <Typography.Text type="secondary">No documents are used in this mode.</Typography.Text>
        ) : (
          data.retrieved_chunks.map((chunk) => (
            <RetrievedChunk key={chunk.chunk_id} chunk={chunk} onView={onView} />
          ))
        )}
      </Flex>
    </Flex>
  );
}
