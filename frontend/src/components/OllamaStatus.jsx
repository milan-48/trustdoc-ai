"use client";

import { Alert, Descriptions, Space, Spin, Tag } from "antd";

import { useOllamaStatus } from "@/hooks/useOllamaStatus";

function ModelAvailability({ model }) {
  // installed is null when Ollama is unreachable, so availability is unknown rather than missing.
  let tag = <Tag>Unknown</Tag>;
  if (model.installed === true) tag = <Tag color="success">Installed</Tag>;
  if (model.installed === false) tag = <Tag color="error">Not installed</Tag>;

  return (
    <Space>
      <span>{model.name}</span>
      {tag}
    </Space>
  );
}

export default function OllamaStatus() {
  const { requestStatus, data, message } = useOllamaStatus();

  if (requestStatus === "loading") {
    return <Spin description={message} />;
  }

  if (requestStatus === "error") {
    return <Alert type="error" title="Ollama status unavailable" description={message} showIcon />;
  }

  const items = [
    {
      key: "connection",
      label: "Ollama connection",
      children: data.accessible ? (
        <Tag color="success">Connected</Tag>
      ) : (
        <Tag color="error">Not reachable</Tag>
      ),
    },
    {
      key: "generation",
      label: "Generation model",
      children: <ModelAvailability model={data.generation_model} />,
    },
    {
      key: "embedding",
      label: "Embedding model",
      children: <ModelAvailability model={data.embedding_model} />,
    },
  ];

  return <Descriptions title="Ollama" bordered column={1} size="small" items={items} />;
}
