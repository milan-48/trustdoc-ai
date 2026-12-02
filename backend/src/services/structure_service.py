# Section structure of trust documents. LangChain's text splitter does not know legal structure,
# but the amendment operations (e.g. "delete subsection (c) of a section") and the source labels
# shown to users need to know which section each paragraph belongs to. This module only labels
# paragraphs; chunking is done by LangChain in chunking_service.py.
#
# The patterns describe the usual numbering of US trust agreements ("6. ARTICLE HEADING",
# "6.2 Section Title.", "(a) ..."). No section number or term is fixed in the code.
import re

ARTICLE_RE = re.compile(r"^(\d{1,2})\.\s+([A-Z][A-Z ,;]+)$")
SECTION_RE = re.compile(r"^(\d{1,2}\.\d{1,2})\.?\s+([A-Z][^\n]{2,80}?)\.$")
DEFINITION_RE = re.compile(r"^\([a-z]\)\s*[“\"]([^”\"]+)[”\"]")
DEFINITIONS_TITLE_RE = re.compile(r"^definitions\b", re.IGNORECASE)
EXHIBIT_RE = re.compile(r"^Exhibit ([A-Z](?:-\d)?)(?::\s*(.+))?$")
EXECUTION_RE = re.compile(r"^IN WITNESS WHEREOF")
# Amendments are numbered instructions ("1. By substituting ...", "2. Article 5 ... is amended").
INSTRUCTION_RE = re.compile(r"^(\d{1,2})\.\s+\S")
# A section an amendment targets: "6.2" or a subsection such as "6.3(c)".
TARGET_RE = re.compile(r"^(\d{1,2}\.\d{1,2})(?:\(([a-z0-9]{1,4})\))?$")


def new_segment(part_type: str, section_number: str, section_title: str | None, **extra) -> dict:
    return {
        "part_type": part_type,
        "section_number": section_number,
        "section_title": section_title,
        "paragraphs": [],
        **extra,
    }


def is_definitions_section(segment: dict) -> bool:
    return segment["part_type"] in ("section", "definition") and bool(
        DEFINITIONS_TITLE_RE.match(segment.get("section_title") or "")
    )


def segment_agreement(paragraphs: list[dict]) -> list[dict]:
    """Group paragraphs of an original or restated agreement into sections, definitions and exhibits."""
    segments = [new_segment("preamble", "Preamble", "Title and recitals")]
    article: dict = {}
    pending_article_heading = None
    in_signature_or_exhibits = False

    for paragraph in paragraphs:
        text = paragraph["text"]
        current = segments[-1]

        exhibit = EXHIBIT_RE.match(text)
        if exhibit:
            in_signature_or_exhibits = True
            segments.append(
                new_segment("exhibit", f"Exhibit {exhibit.group(1)}", exhibit.group(2))
            )
        elif EXECUTION_RE.match(text):
            in_signature_or_exhibits = True
            segments.append(new_segment("execution", "Execution", "Signatures and acknowledgments"))
        elif not in_signature_or_exhibits and ARTICLE_RE.match(text):
            match = ARTICLE_RE.match(text)
            article = {"article_number": match.group(1), "article_title": match.group(2)}
            # The heading is kept as text of the first section in the article.
            pending_article_heading = paragraph
            continue
        elif not in_signature_or_exhibits and SECTION_RE.match(text):
            match = SECTION_RE.match(text)
            segments.append(new_segment("section", match.group(1), match.group(2), **article))
        elif is_definitions_section(current) and DEFINITION_RE.match(text):
            # Only the term is stored, never the printed letter: lettering in filed documents can
            # be wrong (it is in one of the dataset's documents).
            term = DEFINITION_RE.match(text).group(1).strip()
            if current.get("definition_term"):
                segments.append(
                    new_segment(
                        "definition", current["section_number"], current["section_title"], **article
                    )
                )
            else:
                # The first definition stays with the section heading and its lead-in sentence.
                current["part_type"] = "definition"
            segments[-1]["definition_term"] = term

        if pending_article_heading:
            segments[-1]["paragraphs"].append(pending_article_heading)
            pending_article_heading = None
        segments[-1]["paragraphs"].append(paragraph)

    return segments


def split_instructions(paragraphs: list[dict]) -> list[dict]:
    """Numbered instructions of an amendment, each with its paragraphs (the instruction sentence
    followed by any quoted new text). Recitals and the execution part are not instructions."""
    instructions: list[dict] = []
    for paragraph in paragraphs:
        if EXECUTION_RE.match(paragraph["text"]):
            break
        match = INSTRUCTION_RE.match(paragraph["text"])
        if match:
            instructions.append({"instruction": int(match.group(1)), "paragraphs": [paragraph]})
        elif instructions:
            instructions[-1]["paragraphs"].append(paragraph)
    return instructions


def segment_amendment(paragraphs: list[dict], instructions: list[dict]) -> list[dict]:
    """Group an amendment into recitals, one segment per numbered instruction, and execution."""
    descriptions = {item["instruction"]: item["description"] for item in instructions}
    segments = [new_segment("recitals", "Preamble", "Title, recitals and effective date")]
    in_execution = False

    for paragraph in paragraphs:
        text = paragraph["text"]
        instruction = INSTRUCTION_RE.match(text)

        if EXECUTION_RE.match(text):
            in_execution = True
            segments.append(new_segment("execution", "Execution", "Signatures and acceptance"))
        elif instruction and not in_execution:
            number = int(instruction.group(1))
            # The title is the extracted and validated action, e.g. "Adds Section 4.10".
            segments.append(
                new_segment("amendment_instruction", f"Instruction {number}", descriptions.get(number))
            )

        segments[-1]["paragraphs"].append(paragraph)
    return segments


def section_label(segment: dict) -> str:
    """Human-readable location, e.g. 'Section 6.2 – Change of Control' or 'Instruction 1 – ...'."""
    label = segment["section_number"]
    if segment["part_type"] in ("section", "definition"):
        label = f"Section {label}"
    if segment.get("section_title"):
        label += f" – {segment['section_title']}"
    if segment.get("definition_term"):
        label += f": “{segment['definition_term']}”"
    return label


def label_paragraphs(document: dict, paragraphs: list[dict]) -> list[dict]:
    """Return the document's paragraphs, each tagged with its section and source document."""
    if document["document_type"] == "amendment":
        segments = segment_amendment(paragraphs, document["instructions"])
    else:
        segments = segment_agreement(paragraphs)

    labelled = []
    for segment in segments:
        for paragraph in segment["paragraphs"]:
            labelled.append(
                {
                    "text": paragraph["text"],
                    "page_start": paragraph["page_start"],
                    "page_end": paragraph["page_end"],
                    "document_id": document["document_id"],
                    "part_type": segment["part_type"],
                    "section_number": segment["section_number"],
                    "section_title": segment.get("section_title"),
                    "article_number": segment.get("article_number"),
                    "article_title": segment.get("article_title"),
                    "section_label": section_label(segment),
                    "role": "document text",
                }
            )
    return labelled
