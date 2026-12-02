"use client";

import { Alert, Col, Row, Select, Typography } from "antd";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import AssistantAnswer from "@/components/AssistantAnswer";
import ChatComposer from "@/components/ChatComposer";
import { useChat } from "@/components/ChatProvider";
import { LogoIcon } from "@/components/Icons";
import { MODE_OPTIONS, modeLabel, revisionShortLabel } from "@/utils/chatOptions";

function OptionsNotice({ options }) {
  if (options.requestStatus === "error") {
    return <Alert type="error" showIcon title="Revisions unavailable" description={options.message} />;
  }
  if (options.requestStatus === "success" && options.data.revisions.length === 0) {
    return (
      <Alert
        type="info"
        showIcon
        title="No revisions yet"
        description={
          <span>
            Revisions are built from the documents when they are indexed.{" "}
            <Link href="/documents">Index the documents</Link> first.
          </span>
        }
      />
    );
  }
  return null;
}

function EmptyState({ options, onPick }) {
  const data = options.data;
  return (
    <div className="empty-state">
      <span className="empty-logo">
        <LogoIcon size={28} />
      </span>
      <Typography.Title level={2} className="empty-title">
        What would you like to know?
      </Typography.Title>
      <Typography.Text type="secondary" className="empty-subtitle">
        Ask about {data ? `the ${data.trust_name}` : "the trust"}: its agreement, amendments and
        restatements. Pick a revision above to see the provisions as they stood in that version.
        Each question is answered on its own; earlier answers in the conversation are not used.
      </Typography.Text>
      <OptionsNotice options={options} />
      <div className="example-grid">
        {(data?.example_questions ?? []).map((example) => (
          <button type="button" key={example} className="example-card" onClick={() => onPick(example)}>
            {example}
          </button>
        ))}
      </div>
    </div>
  );
}

function ChatTurn({ turn }) {
  const comparing = turn.results.length > 1;
  return (
    <div className={`chat-turn${comparing ? " compare" : ""}`}>
      <div className="user-row">
        <div className="user-bubble">{turn.question}</div>
        <Typography.Text type="secondary" className="small-note user-meta">
          {revisionShortLabel(turn.revisionLabel)} · {comparing ? "All modes" : modeLabel(turn.results[0].mode)} ·
          Answered independently
        </Typography.Text>
      </div>
      {comparing ? (
        <Row gutter={[12, 12]}>
          {turn.results.map((result) => (
            <Col key={result.mode} xs={24} lg={8}>
              <div className="compare-card">
                <AssistantAnswer result={result} showModeLabel />
              </div>
            </Col>
          ))}
        </Row>
      ) : (
        <div className="assistant-row">
          <span className="assistant-avatar">
            <LogoIcon size={16} />
          </span>
          <AssistantAnswer result={turn.results[0]} />
        </div>
      )}
    </div>
  );
}

export default function ChatPage() {
  const { options, turns, revision, setRevision, mode, setMode, compareAll, setCompareAll, busy, ask } = useChat();
  const revisionOptions = (options.data?.revisions ?? []).map((item) => ({
    value: item.revision,
    label: item.label,
  }));
  const ready = revision != null;
  const [question, setQuestion] = useState("");
  const endRef = useRef(null);

  // Keep the newest message in view as answers arrive, like a chat app.
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  function submit(text = question) {
    const trimmed = text.trim();
    if (!trimmed || busy || !ready) return;
    setQuestion("");
    ask(trimmed, compareAll ? MODE_OPTIONS.map((option) => option.value) : [mode]);
  }

  return (
    <div className="chat-page">
      <div className="chat-toolbar">
        <Select
          value={revision}
          onChange={setRevision}
          options={revisionOptions}
          placeholder="No revisions"
          variant="filled"
          disabled={busy || !ready}
          popupMatchSelectWidth={false}
          className="revision-select"
          aria-label="Document revision"
        />
        <Select
          value={compareAll ? "all" : mode}
          onChange={setMode}
          options={compareAll ? [{ value: "all", label: "All modes" }] : MODE_OPTIONS}
          variant="filled"
          disabled={busy || compareAll}
          popupMatchSelectWidth={false}
          className="mode-select"
          aria-label="Mode"
        />
      </div>

      <div className="chat-scroll">
        {turns.length === 0 ? (
          <EmptyState options={options} onPick={(example) => submit(example)} />
        ) : (
          <div className="chat-thread">
            {turns.map((turn) => (
              <ChatTurn key={turn.id} turn={turn} />
            ))}
            <div ref={endRef} />
          </div>
        )}
      </div>

      <div className="composer-area">
        <ChatComposer
          value={question}
          onChange={setQuestion}
          onSubmit={() => submit()}
          busy={busy}
          disabled={!ready}
          compareAll={compareAll}
          onCompareAllChange={setCompareAll}
        />
        <Typography.Text type="secondary" className="small-note composer-disclaimer">
          Answers use only the {options.data?.document_count ?? ""} documents in the dataset and are not
          legal advice. Each question is answered independently. The latest available revision is the
          latest document in the dataset, not necessarily the agreement in force.
        </Typography.Text>
      </div>
    </div>
  );
}
