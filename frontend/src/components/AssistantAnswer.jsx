"use client";

import { Alert, Button, Drawer, Flex, Popover, Typography } from "antd";
import { useState } from "react";

import RetrievalDetails from "@/components/RetrievalDetails";
import SourcePassages from "@/components/SourcePassages";
import SourceViewer from "@/components/SourceViewer";
import { modeLabel } from "@/utils/chatOptions";

// Same grouping the backend uses to validate citations, e.g. [S1], [S1][S2] or [S1, S2].
const CITATION_GROUP_RE = /\[([^[\]]*S\d+[^[\]]*)\]/g;
const SOURCE_ID_RE = /S\d+/g;

function CitationDetails({ citation, onView }) {
  return (
    <div className="citation-popover">
      <Typography.Text strong>{citation.section_label}</Typography.Text>
      <SourcePassages provenance={citation.provenance} />
      <Button type="link" size="small" className="details-link" onClick={() => onView(citation)}>
        View highlighted page
      </Button>
    </div>
  );
}

function CitationChip({ sourceId, citation, onView }) {
  if (!citation) {
    return (
      <span className="citation-chip invalid" title="Not one of the supplied sources">
        {sourceId}
      </span>
    );
  }
  return (
    <Popover content={<CitationDetails citation={citation} onView={onView} />}>
      <button type="button" className="citation-chip" onClick={() => onView(citation)}>
        {sourceId}
      </button>
    </Popover>
  );
}

// Renders the answer with its [S…] markers turned into chips that show the cited source.
function AnswerText({ answer, citationsById, onView }) {
  const parts = [];
  let lastIndex = 0;
  for (const match of answer.matchAll(CITATION_GROUP_RE)) {
    parts.push(answer.slice(lastIndex, match.index));
    for (const sourceId of match[1].match(SOURCE_ID_RE)) {
      parts.push(
        <CitationChip
          key={`${match.index}-${sourceId}`}
          sourceId={sourceId}
          citation={citationsById[sourceId]}
          onView={onView}
        />
      );
    }
    lastIndex = match.index + match[0].length;
  }
  parts.push(answer.slice(lastIndex));
  return <div className="answer-text">{parts}</div>;
}

function Sources({ data, onView }) {
  if (data.mode === "without_rag") {
    return (
      <Typography.Text type="secondary" className="small-note">
        No documents are used in this mode.
      </Typography.Text>
    );
  }
  // The backend marks a RAG answer without any valid citation as unsupported; it is never
  // given citations it did not make.
  if (data.support_status === "unsupported") {
    return (
      <Alert
        type="warning"
        showIcon
        title="Unsupported answer: it cites none of the retrieved sources"
        description="Check it against the retrieved chunks in Retrieval details before relying on it."
      />
    );
  }
  if (data.citations.length === 0) {
    return (
      <Typography.Text type="secondary" className="small-note">
        No sources cited.
      </Typography.Text>
    );
  }
  return (
    <Flex gap={6} wrap align="center">
      <Typography.Text type="secondary" className="small-note">
        Sources
      </Typography.Text>
      {data.citations.map((citation) => (
        <Popover key={citation.source_id} content={<CitationDetails citation={citation} onView={onView} />}>
          <button type="button" className="source-tag" onClick={() => onView(citation)}>
            {citation.source_id} · {citation.section_label}
          </button>
        </Popover>
      ))}
    </Flex>
  );
}

function Thinking({ status }) {
  if (status === "pending") {
    return (
      <Typography.Text type="secondary" className="small-note">
        Queued – runs after the previous mode finishes
      </Typography.Text>
    );
  }
  return (
    <Flex align="center" gap="small">
      <span className="typing-dots" aria-hidden="true">
        <span />
        <span />
        <span />
      </span>
      <Typography.Text type="secondary" className="small-note">
        Generating answer…
      </Typography.Text>
    </Flex>
  );
}

export default function AssistantAnswer({ result, showModeLabel }) {
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [viewedCitation, setViewedCitation] = useState(null);
  const label = showModeLabel && <div className="answer-mode">{modeLabel(result.mode)}</div>;

  if (result.status === "pending" || result.status === "loading") {
    return (
      <div className="assistant-answer">
        {label}
        <Thinking status={result.status} />
      </div>
    );
  }
  if (result.status === "error") {
    return (
      <div className="assistant-answer">
        {label}
        <Alert type="error" showIcon title="Request failed" description={result.error} />
      </div>
    );
  }

  const { data } = result;
  const citationsById = Object.fromEntries(data.citations.map((citation) => [citation.source_id, citation]));
  const seconds = (data.total_response_time_ms / 1000).toFixed(1);

  return (
    <div className="assistant-answer">
      {label}
      <AnswerText answer={data.answer} citationsById={citationsById} onView={setViewedCitation} />
      {data.invalid_citations.length > 0 && (
        <Alert
          type="warning"
          showIcon
          title={`The answer cites sources that were not supplied: ${data.invalid_citations.join(", ")}`}
        />
      )}
      <Sources data={data} onView={setViewedCitation} />
      <Flex align="center" gap="small" wrap className="answer-footer">
        <Typography.Text type="secondary" className="small-note">
          {seconds} s · {data.generation_model}
        </Typography.Text>
        <Typography.Text copyable={{ text: data.answer, tooltips: ["Copy answer", "Copied"] }} />
        <Button type="link" size="small" onClick={() => setDetailsOpen(true)} className="details-link">
          Retrieval details
        </Button>
      </Flex>
      <SourceViewer citation={viewedCitation} data={data} onClose={() => setViewedCitation(null)} />
      <Drawer
        title={`${modeLabel(data.mode)} · ${data.selected_revision.label}`}
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        size={640}
        destroyOnHidden
      >
        <Flex vertical gap="middle">
          <Typography.Text type="secondary">{data.question}</Typography.Text>
          <Typography.Text type="secondary" className="small-note">
            Citation identifiers are checked against the supplied sources; this does not prove the
            cited text supports the statement.
          </Typography.Text>
          <RetrievalDetails data={data} onView={setViewedCitation} />
        </Flex>
      </Drawer>
    </div>
  );
}
