export const MODE_OPTIONS = [
  { value: "without_rag", label: "Without RAG" },
  { value: "standard_rag", label: "Standard RAG" },
  { value: "version_aware_rag", label: "Version-Aware RAG" },
];

export const DEFAULT_MODE = "version_aware_rag";

export function modeLabel(mode) {
  return MODE_OPTIONS.find((option) => option.value === mode)?.label ?? mode;
}

export function formatPages(pageStart, pageEnd) {
  if (pageStart == null) return "page unknown";
  return pageStart === pageEnd ? `PDF p. ${pageStart}` : `PDF pp. ${pageStart}–${pageEnd}`;
}

// "V2" from a backend label such as "V2 – Original agreement (2005) + amendment (2007)", for
// compact places such as the message metadata.
export function revisionShortLabel(label) {
  return label?.split(" – ")[0] ?? "";
}
