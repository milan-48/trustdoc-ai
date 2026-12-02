"use client";

import { createContext, useContext, useState } from "react";

import { useChatOptions } from "@/hooks/useChatOptions";
import { ApiError } from "@/services/apiClient";
import { askQuestion } from "@/services/chatService";
import { DEFAULT_MODE } from "@/utils/chatOptions";

const ChatContext = createContext(null);

// Held above the pages so the conversation survives visiting Documents or Status. It lives
// only in memory: the backend answers every question independently and stores no history.
export function ChatProvider({ children }) {
  const [turns, setTurns] = useState([]);
  // Revisions are derived by the backend from the documents, so the chat page has no fixed list.
  const options = useChatOptions();
  const revisions = options.data?.revisions ?? [];
  const [chosenRevision, setRevision] = useState(null);
  // A choice that no longer exists after re-indexing falls back to the latest revision.
  const revision = revisions.some((item) => item.revision === chosenRevision)
    ? chosenRevision
    : (options.data?.default_revision ?? null);
  const [mode, setMode] = useState(DEFAULT_MODE);
  const [compareAll, setCompareAll] = useState(false);
  const [busy, setBusy] = useState(false);

  function updateResult(turnId, index, update) {
    setTurns((current) =>
      current.map((turn) =>
        turn.id === turnId
          ? {
              ...turn,
              results: turn.results.map((item, i) => (i === index ? { ...item, ...update } : item)),
            }
          : turn
      )
    );
  }

  async function ask(question, modes) {
    const turnId = Date.now();
    const revisionLabel = revisions.find((item) => item.revision === revision)?.label ?? "";
    setBusy(true);
    setTurns((current) => [
      ...current,
      {
        id: turnId,
        question,
        revision,
        revisionLabel,
        results: modes.map((item) => ({ mode: item, status: "pending" })),
      },
    ]);

    // One request at a time: the backend runs a single local model, so parallel requests
    // would only queue and make the measured response times harder to compare.
    for (const [index, item] of modes.entries()) {
      updateResult(turnId, index, { status: "loading" });
      try {
        const response = await askQuestion({ question, mode: item, revision });
        updateResult(turnId, index, { status: "success", data: response.data });
      } catch (error) {
        updateResult(turnId, index, {
          status: "error",
          error: error instanceof ApiError ? error.message : "Request failed",
        });
      }
    }
    setBusy(false);
  }

  function newChat() {
    if (!busy) setTurns([]);
  }

  const value = {
    options,
    turns,
    revision,
    setRevision,
    mode,
    setMode,
    compareAll,
    setCompareAll,
    busy,
    ask,
    newChat,
  };
  return <ChatContext.Provider value={value}>{children}</ChatContext.Provider>;
}

export function useChat() {
  return useContext(ChatContext);
}
