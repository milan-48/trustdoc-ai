"use client";

import { Typography } from "antd";

import { formatPages } from "@/utils/chatOptions";

// Lists every document passage behind a source; a reconstructed section has several.
export default function SourcePassages({ provenance }) {
  return (
    <ul className="passage-list">
      {provenance.map((passage) => (
        <li key={`${passage.document_id}-${passage.text_start}`}>
          <Typography.Text>
            {passage.filename}, {passage.section_label}, {formatPages(passage.page_start, passage.page_end)}
          </Typography.Text>{" "}
          <Typography.Text type="secondary">({passage.role})</Typography.Text>
        </li>
      ))}
    </ul>
  );
}
