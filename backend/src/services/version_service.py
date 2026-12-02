# Revision snapshots: the full text of the trust agreement after each document of the dataset.
#
# Everything here is driven by metadata extracted from the documents (extraction_service.py):
#   - documents are put in revision order by their signing dates;
#   - an original or a restatement starts a new base text (a restatement replaces the agreement
#     in its entirety, so earlier documents are never merged into it);
#   - an amendment is applied to the previous revision with three generic operations: add a
#     section, delete a section or subsection, replace the paragraphs that new text corresponds to.
# The operations only move original wording around; no legal text is generated. When an
# operation cannot locate its text exactly, the instruction is reported as not applied (a warning
# on the revision) and the amendment's own text still stays searchable in the revision.
import difflib
import re

from src.schemas.document_schema import AmendmentInstruction, CatalogDocument, RevisionInfo
from src.services.structure_service import SECTION_RE, TARGET_RE

ENUMERATOR_RE = re.compile(r"^\(([a-z0-9]{1,4})\)\s")
OPENING_RE = re.compile(r"[a-z0-9]+")
# How many opening words are compared to decide that a new paragraph replaces an old one, and how
# similar they must be (difflib ratio). Paragraph labels such as "(2)" are matched first.
OPENING_WORDS = 12
MIN_OPENING_SIMILARITY = 0.6
TYPE_NAMES = {"original": "Original agreement", "restatement": "Restated agreement"}
SECTION_FIELDS = ("part_type", "section_number", "section_title", "article_number", "article_title", "section_label")


class VersionResolutionError(Exception):
    pass


def link_amended_documents(documents: list[CatalogDocument]) -> list[str]:
    """Link each amendment or restatement to the document in the collection that it says it
    changes, by matching the extracted agreement date with the documents' signing dates."""
    warnings = []
    for document in documents:
        if not document.amended_agreement_date:
            continue
        matches = [
            other
            for other in documents
            if other is not document and other.signed_date == document.amended_agreement_date
        ]
        if len(matches) == 1:
            document.amended_document_id = matches[0].document_id
        else:
            warnings.append(
                f"{document.filename} changes an agreement dated {document.amended_agreement_date}; "
                + ("no document in the collection has that date." if not matches else "several documents have that date.")
            )
    return warnings


def order_documents(documents: list[CatalogDocument]) -> tuple[list[CatalogDocument], list[str]]:
    """Revision order = signing date order. Documents without a signing date or type cannot be
    placed reliably and are left out of the revisions, with a warning."""
    warnings = []
    placeable = []
    for document in documents:
        if document.signed_date and document.document_type:
            placeable.append(document)
        else:
            warnings.append(
                f"{document.filename} is not used in any revision: its signing date or document "
                "type could not be determined."
            )
    return sorted(placeable, key=lambda document: document.signed_date), warnings


def section_sort_key(section_number: str) -> tuple[int, int]:
    article, section = section_number.split(".")
    return int(article), int(section)


def section_indexes(paragraphs: list[dict], section_number: str) -> list[int]:
    indexes = [
        index
        for index, paragraph in enumerate(paragraphs)
        if paragraph["part_type"] in ("section", "definition") and paragraph["section_number"] == section_number
    ]
    if not indexes or indexes != list(range(indexes[0], indexes[-1] + 1)):
        raise VersionResolutionError(f"Section {section_number} was not found in the agreement")
    return indexes


def relabel(paragraphs: list[dict], section_from: dict, role: str) -> list[dict]:
    """Amendment text placed into the agreement keeps its own document and pages, but takes the
    section it now belongs to."""
    return [
        {**paragraph, **{field: section_from[field] for field in SECTION_FIELDS}, "role": role}
        for paragraph in paragraphs
    ]


def parse_target(target: str) -> tuple[str, str | None]:
    match = TARGET_RE.match(target or "")
    if not match:
        raise VersionResolutionError(f"Unsupported target {target!r}")
    return match.group(1), match.group(2)


def enumerator(text: str) -> str | None:
    match = ENUMERATOR_RE.match(text)
    return match.group(1) if match else None


def next_enumerator(label: str) -> str:
    return str(int(label) + 1) if label.isdigit() else chr(ord(label[-1]) + 1)


def add_section(paragraphs: list[dict], new_text: list[dict], target: str, role: str) -> list[dict]:
    """Insert a whole new section after the last existing section before it in the same article."""
    section_number, _ = parse_target(target)
    if any(p["section_number"] == section_number and p["part_type"] == "section" for p in paragraphs):
        raise VersionResolutionError(f"Section {section_number} already exists")
    heading = (
        re.match(rf'^["“]?{re.escape(section_number)}\.?\s+(.+?)\.(\s|$)', new_text[0]["text"])
        if new_text
        else None
    )
    if not heading:
        raise VersionResolutionError(f"The new text of Section {section_number} was not found")

    article = section_number.split(".")[0]
    predecessors = sorted(
        {
            p["section_number"]
            for p in paragraphs
            if p["part_type"] == "section"
            and p["section_number"].split(".")[0] == article
            and section_sort_key(p["section_number"]) < section_sort_key(section_number)
        },
        key=section_sort_key,
    )
    if not predecessors:
        raise VersionResolutionError(f"No position found for Section {section_number}")
    position = section_indexes(paragraphs, predecessors[-1])[-1] + 1
    neighbour = paragraphs[position - 1]
    section = {
        "part_type": "section",
        "section_number": section_number,
        "section_title": heading.group(1),
        "article_number": neighbour["article_number"],
        "article_title": neighbour["article_title"],
        "section_label": f"Section {section_number} – {heading.group(1)}",
    }
    return paragraphs[:position] + relabel(new_text, section, role) + paragraphs[position:]


def delete_text(paragraphs: list[dict], target: str) -> list[dict]:
    """Delete a whole section, or one lettered/numbered subsection of it."""
    section_number, subsection = parse_target(target)
    indexes = section_indexes(paragraphs, section_number)
    if subsection is None:
        return paragraphs[: indexes[0]] + paragraphs[indexes[-1] + 1 :]

    starts = [i for i in indexes if enumerator(paragraphs[i]["text"]) == subsection]
    if len(starts) != 1:
        raise VersionResolutionError(f"Subsection {target} was not found exactly once")
    start = starts[0]
    sibling = next_enumerator(subsection)
    ends = [i for i in indexes if i > start and enumerator(paragraphs[i]["text"]) == sibling]
    if ends:
        end = ends[0]
    elif start == indexes[-1]:
        end = start + 1
    else:
        # Text after the last subsection may belong to it or to the whole section; guessing could
        # delete a provision that is still in force.
        raise VersionResolutionError(f"The end of subsection {target} could not be identified")
    return paragraphs[:start] + paragraphs[end:]


def opening_similarity(new_text: str, old_text: str) -> float:
    new_words = OPENING_RE.findall(new_text.lower())[:OPENING_WORDS]
    old_words = OPENING_RE.findall(old_text.lower())[:OPENING_WORDS]
    return difflib.SequenceMatcher(None, new_words, old_words).ratio()


def matching_paragraph(new_paragraph: dict, paragraphs: list[dict], indexes: list[int]) -> int | None:
    """The old paragraph of the section that a new paragraph replaces: the one with the same label
    such as "(2)" if that label is unique, otherwise the one with clearly the same opening words."""
    label = enumerator(new_paragraph["text"])
    if label:
        same_label = [i for i in indexes if enumerator(paragraphs[i]["text"]) == label]
        return same_label[0] if len(same_label) == 1 else None
    scores = sorted(
        ((opening_similarity(new_paragraph["text"], paragraphs[i]["text"]), i) for i in indexes),
        reverse=True,
    )
    if not scores or scores[0][0] < MIN_OPENING_SIMILARITY:
        return None
    if len(scores) > 1 and scores[1][0] == scores[0][0]:
        return None
    return scores[0][1]


def replace_text(paragraphs: list[dict], new_text: list[dict], target: str, role: str) -> list[dict]:
    """Replace the part of a section that the amendment's new text corresponds to.

    If the new text starts with the section heading, the whole section is replaced. Otherwise each
    new paragraph is matched to the old paragraph it replaces; the old paragraphs from the first
    to the last match are replaced and everything else in the section is kept. This is how an
    amendment that substitutes "the definition ... through paragraph (4)" leaves the rest of the
    section unchanged.
    """
    section_number, _ = parse_target(target)
    indexes = section_indexes(paragraphs, section_number)
    if not new_text:
        raise VersionResolutionError(f"The new text for Section {section_number} was not found")

    heading = re.match(rf'^["“]?{re.escape(section_number)}\.?\s', new_text[0]["text"])
    if heading:
        # Keep anything printed before the section heading (e.g. the article heading).
        headings = [i for i in indexes if SECTION_RE.match(paragraphs[i]["text"])]
        start = headings[0] if headings else indexes[0]
        replacement = relabel(new_text, paragraphs[start], role)
        return paragraphs[:start] + replacement + paragraphs[indexes[-1] + 1 :]

    matches = [matching_paragraph(paragraph, paragraphs, indexes) for paragraph in new_text]
    if matches[0] is None:
        raise VersionResolutionError(
            f"Where the new text begins in Section {section_number} could not be identified"
        )
    found = [index for index in matches if index is not None]
    if found != sorted(found) or len(set(found)) != len(found):
        raise VersionResolutionError(
            f"The new text does not line up with the paragraphs of Section {section_number}"
        )
    start, end = found[0], found[-1]
    return paragraphs[:start] + relabel(new_text, paragraphs[start], role) + paragraphs[end + 1 :]


def instruction_text(amendment_paragraphs: list[dict], number: int) -> list[dict]:
    """New text quoted in an instruction: its paragraphs after the instruction sentence."""
    paragraphs = [
        paragraph
        for paragraph in amendment_paragraphs
        if paragraph["part_type"] == "amendment_instruction"
        and paragraph["section_number"] == f"Instruction {number}"
    ]
    return paragraphs[1:]


def apply_instruction(paragraphs: list[dict], instruction: AmendmentInstruction, new_text: list[dict], role: str) -> list[dict]:
    if instruction.action == "add":
        return add_section(paragraphs, new_text, instruction.target_section, role)
    if instruction.action == "delete":
        return delete_text(paragraphs, instruction.target_section)
    return replace_text(paragraphs, new_text, instruction.target_section, role)


def apply_amendment(
    paragraphs: list[dict], amendment: CatalogDocument, amendment_paragraphs: list[dict], warnings: list[str]
) -> list[dict]:
    for instruction in amendment.instructions:
        if instruction.action == "none":
            instruction.status = "no_change"
            continue
        if instruction.action is None:
            instruction.status = "not_applied"
            warnings.append(
                f"{amendment.title}, instruction {instruction.instruction}: not applied "
                f"because its action could not be determined. {instruction.note or ''}".strip()
            )
            continue
        verb = {"modify": "substituted", "add": "added", "delete": "deleted"}[instruction.action]
        role = f"{verb} by {amendment.title}, instruction {instruction.instruction}"
        new_text = instruction_text(amendment_paragraphs, instruction.instruction)
        try:
            paragraphs = apply_instruction(paragraphs, instruction, new_text, role)
            instruction.status = "applied"
        except VersionResolutionError as error:
            instruction.status = "not_applied"
            instruction.note = str(error)
            warnings.append(
                f"{amendment.title}, instruction {instruction.instruction} "
                f"({instruction.description.lower()}): not applied. {error}."
            )

    # The amendment itself stays searchable in the revision, so its recitals, signing date and
    # instructions (including deletions, which leave no text behind) can still be cited.
    return paragraphs + [{**paragraph, "role": "amendment record"} for paragraph in amendment_paragraphs]


def year(document: CatalogDocument) -> str:
    return document.signed_date[:4] if document.signed_date else "date not stated"


def revision_label(number: int, base: CatalogDocument, amendments: list[CatalogDocument]) -> str:
    label = f"V{number} – {TYPE_NAMES[base.document_type]} ({year(base)})"
    if amendments:
        noun = "amendment" if len(amendments) == 1 else "amendments"
        label += f" + {noun} ({', '.join(year(amendment) for amendment in amendments)})"
    return label


def build_revisions(
    documents: list[CatalogDocument], paragraphs_by_document: dict
) -> tuple[list[RevisionInfo], dict[int, list[dict]], list[str]]:
    """Full text of every revision as an ordered list of labelled paragraphs.

    LangChain's splitter runs on these texts afterwards, so amendments are applied before any
    chunking and a chunk can never mix a provision with the text that replaced it.
    Returns the revision descriptions, their paragraphs and collection-level warnings.
    """
    ordered, warnings = order_documents(documents)
    revisions: list[RevisionInfo] = []
    texts: dict[int, list[dict]] = {}
    base: CatalogDocument | None = None
    amendments: list[CatalogDocument] = []
    paragraphs: list[dict] = []

    for document in ordered:
        revision_warnings: list[str] = []
        if document.document_type in TYPE_NAMES:
            base, amendments = document, []
            role = "restated text" if document.document_type == "restatement" else "original text"
            paragraphs = [{**p, "role": role} for p in paragraphs_by_document[document.document_id]]
        elif base is None:
            warnings.append(f"{document.filename} amends an agreement that is not in the collection.")
            continue
        elif document.amended_document_id != base.document_id:
            # Applying an amendment to text it does not name could change the wrong agreement,
            # so it is left out of the revisions and reported instead.
            if document.amended_document_id is None:
                reason = "the agreement it amends could not be matched to a document in the collection"
            else:
                reason = f"it amends {document.amended_document_id}, not the current base text {base.document_id}"
            message = f"{document.title} was not applied to any revision: {reason}."
            document.warnings.append(message)
            warnings.append(message)
            continue
        else:
            paragraphs = apply_amendment(
                paragraphs, document, paragraphs_by_document[document.document_id], revision_warnings
            )
            amendments = amendments + [document]

        number = len(revisions) + 1
        document.version = number
        texts[number] = paragraphs
        revisions.append(
            RevisionInfo(
                revision=number,
                label=revision_label(number, base, amendments),
                latest=False,
                base_document_id=base.document_id,
                amendment_document_ids=[amendment.document_id for amendment in amendments],
                warnings=revision_warnings,
            )
        )

    if revisions:
        # The latest document in the dataset, which is not necessarily the agreement in force.
        revisions[-1].latest = True
        revisions[-1].label += " · Latest available revision"
    return revisions, texts, warnings


def describe_revision(revision: RevisionInfo, documents_by_id: dict[str, CatalogDocument]) -> dict:
    def document_info(document_id: str) -> dict:
        document = documents_by_id[document_id]
        return {
            "document_id": document.document_id,
            "title": document.title,
            "filename": document.filename,
            "document_type": document.document_type,
            "signed_date": document.signed_date,
            "effective_date": document.effective_date,
        }

    return {
        "revision": revision.revision,
        "label": revision.label,
        "base_document": document_info(revision.base_document_id),
        "applied_amendments": [
            {
                **document_info(document_id),
                "instructions": [
                    instruction.model_dump() for instruction in documents_by_id[document_id].instructions
                ],
            }
            for document_id in revision.amendment_document_ids
        ],
        "warnings": revision.warnings,
        "note": (
            "Built from metadata the local LLM extracted from the documents and validated against "
            "their text. Revisions follow signing-date order; they do not determine which agreement "
            "is legally in force, and effective dates are shown but not interpreted."
        ),
    }
