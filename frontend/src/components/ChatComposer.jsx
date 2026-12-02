"use client";

import { Button, Input, Switch, Tooltip, Typography } from "antd";

import { SendIcon } from "@/components/Icons";

const MAX_QUESTION_LENGTH = 500;

export default function ChatComposer({ value, onChange, onSubmit, busy, disabled, compareAll, onCompareAllChange }) {
  const canSend = value.trim().length > 0 && !busy && !disabled;

  function handleKeyDown(event) {
    // Enter sends, Shift+Enter adds a line, as in common chat apps.
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      if (canSend) onSubmit();
    }
  }

  return (
    <div className="composer">
      <Input.TextArea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={disabled ? "Index the documents to start asking…" : "Ask about the trust documents…"}
        autoSize={{ minRows: 1, maxRows: 6 }}
        maxLength={MAX_QUESTION_LENGTH}
        variant="borderless"
        aria-label="Question"
        className="composer-input"
      />
      <div className="composer-toolbar">
        <label className="compare-toggle">
          <Switch size="small" checked={compareAll} onChange={onCompareAllChange} disabled={busy} />
          <Typography.Text className="small-note">Compare all modes</Typography.Text>
        </label>
        <div className="composer-actions">
          <Typography.Text type="secondary" className="small-note">
            {value.length}/{MAX_QUESTION_LENGTH}
          </Typography.Text>
          <Tooltip title={busy ? "Waiting for the current answer" : "Send (Enter)"}>
            <Button
              type="primary"
              shape="circle"
              icon={<SendIcon />}
              onClick={onSubmit}
              disabled={!canSend}
              loading={busy}
              aria-label="Send question"
            />
          </Tooltip>
        </div>
      </div>
    </div>
  );
}
