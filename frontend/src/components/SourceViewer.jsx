"use client";

import { Alert, Flex, Image, Modal, Segmented, Spin, Typography } from "antd";
import { useState } from "react";

import { useSourcePages } from "@/hooks/useSourcePages";

function pageKey(page) {
  return `${page.document_id}:${page.page}`;
}

// Pages from several documents (a reconstructed revision) are told apart by document order.
function pageLabel(page, documentIds) {
  return documentIds.length === 1
    ? `PDF p. ${page.page}`
    : `Doc ${documentIds.indexOf(page.document_id) + 1} · p. ${page.page}`;
}

function SourcePageImages({ data }) {
  // Open on the page with the closest wording match, otherwise on the first cited page.
  const initial = data.pages.find((page) => page.contains_focus) ?? data.pages[0];
  const [selected, setSelected] = useState(pageKey(initial));
  const page = data.pages.find((item) => pageKey(item) === selected) ?? initial;
  const documentIds = [...new Set(data.pages.map((item) => item.document_id))];

  return (
    <Flex vertical gap="middle">
      <Flex gap="middle" wrap align="center" className="source-legend">
        <span>
          <span className="legend-swatch passage" /> Cited passage
        </span>
        {data.focus_paragraph && (
          <span>
            <span className="legend-swatch focus" /> Closest wording to the answer
          </span>
        )}
      </Flex>
      {data.pages.length > 1 && (
        <Segmented
          value={selected}
          onChange={setSelected}
          options={data.pages.map((item) => ({
            value: pageKey(item),
            label: pageLabel(item, documentIds),
          }))}
          className="page-switcher"
        />
      )}
      <Typography.Text type="secondary" className="small-note">
        {page.filename} · PDF page {page.page}
      </Typography.Text>
      <div className="source-page">
        <Image
          src={page.image}
          width="100%"
          alt={`${page.filename}, PDF page ${page.page}, with the cited passage highlighted`}
          preview={{ mask: "Click to zoom" }}
        />
      </div>
      {data.omitted_pages > 0 && (
        <Alert type="warning" showIcon title={`${data.omitted_pages} further page(s) not shown`} />
      )}
      <Typography.Text type="secondary" className="small-note">
        Highlights are placed by matching the source text to the PDF page. The orange highlight is
        the paragraph sharing the most words with the answer; it guides the eye but does not prove
        the text supports the answer. Residential addresses are blacked out.
      </Typography.Text>
    </Flex>
  );
}

// Shows the original PDF pages behind a citation or retrieved chunk, with its text highlighted.
// Retrieved chunks that were not cited have no source_id; the whole answer is then compared.
export default function SourceViewer({ citation, data, onClose }) {
  const pages = useSourcePages(
    data.retrieval_collection,
    citation?.chunk_id ?? null,
    citation?.source_id ?? null,
    data.answer
  );

  return (
    <Modal
      open={Boolean(citation)}
      onCancel={onClose}
      footer={null}
      width={920}
      destroyOnHidden
      title={citation ? [citation.source_id, citation.section_label].filter(Boolean).join(" · ") : ""}
    >
      {pages.requestStatus === "loading" && (
        <Flex justify="center" className="source-loading">
          <Spin description="Rendering PDF pages…" />
        </Flex>
      )}
      {pages.requestStatus === "error" && <Alert type="error" showIcon title={pages.message} />}
      {pages.requestStatus === "success" && (
        <SourcePageImages key={pages.data.chunk_id} data={pages.data} />
      )}
    </Modal>
  );
}
