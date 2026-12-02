import base64
import difflib
import json
import re

import pymupdf
from fastapi import status

from src.config.settings import settings
from src.repositories import vector_repository
from src.schemas.document_schema import SourcePage, SourcePagesData, SourcePagesRequest
from src.services import document_service
from src.utils.exceptions import AppException
from src.utils.redaction import find_residential_addresses

TOKEN_RE = re.compile(r"[a-z0-9]+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
CITATION_GROUP_RE = re.compile(r"\[([^\[\]]*S\d+[^\[\]]*)\]")
TRAILING_CITATION_RE = re.compile(r"([.!?])\s*((?:\[[^\[\]]*S\d+[^\[\]]*\]\s*)+)")

# Runs shorter than this are ignored, so common phrases ("of the Company") elsewhere on the
# page are not highlighted as part of the passage.
MIN_MATCH_TOKENS = 6
# A paragraph must share at least this many content words with the answer to be emphasised.
MIN_FOCUS_TERMS = 4
# Upper bound on pages rendered for one source; omitted pages are reported, never hidden.
MAX_PAGES = 8
RENDER_ZOOM = 1.6
PASSAGE_FILL = (1.0, 0.84, 0.2)
FOCUS_FILL = (1.0, 0.45, 0.0)
# Three consecutive words of an address still on the page means redaction did not work.
REDACTION_CHECK_TOKENS = 3

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was", "were", "has", "have",
    "had", "any", "all", "such", "shall", "which", "who", "whom", "its", "his", "her", "their",
    "not", "but", "may", "under", "upon", "into", "than", "then", "other", "each", "been",
    "being", "will", "would", "according", "section", "provided", "sources", "source", "does",
    "what", "when", "there", "these", "those", "also",
}


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def content_terms(text: str) -> set[str]:
    return {token for token in tokenize(text) if len(token) >= 3 and token not in STOPWORDS}


def cited_sentences(answer: str, source_id: str | None) -> str:
    """The answer sentences that cite this source, or the whole answer if none do."""
    if not source_id:
        return answer
    # The model often cites after the full stop ("... Control. [S1]"); move such markers before
    # it so they stay with the sentence they support.
    normalized = TRAILING_CITATION_RE.sub(
        lambda match: f" {match.group(2).strip()}{match.group(1)} ", answer
    )
    sentences = [
        sentence
        for sentence in SENTENCE_SPLIT_RE.split(normalized)
        if any(
            source_id in re.findall(r"S\d+", group)
            for group in CITATION_GROUP_RE.findall(sentence)
        )
    ]
    return " ".join(sentences) or answer


def find_focus_paragraph(paragraphs: list[str], answer_text: str) -> int | None:
    """Paragraph with the most content words in common with the answer.

    A deterministic word-overlap match used only to guide the reader's eye; it does not check
    that the paragraph supports the answer.
    """
    answer_terms = content_terms(answer_text)
    best_index, best_score = None, 0
    for index, paragraph in enumerate(paragraphs):
        score = len(answer_terms & content_terms(paragraph))
        if score > best_score:
            best_index, best_score = index, score
    return best_index if best_score >= MIN_FOCUS_TERMS else None


def page_words(page: pymupdf.Page) -> tuple[list, list[str], list[int]]:
    """Words with positions, plus a token list mapping each token back to its word."""
    words = page.get_text("words")
    tokens, owners = [], []
    for index, word in enumerate(words):
        for token in tokenize(word[4]):
            tokens.append(token)
            owners.append(index)
    return words, tokens, owners


def line_rects(words: list, indexes: set[int]) -> list[pymupdf.Rect]:
    lines: dict = {}
    for index in indexes:
        x0, y0, x1, y1, _, block, line, _ = words[index]
        rect = pymupdf.Rect(x0, y0, x1, y1)
        lines[(block, line)] = lines[(block, line)] | rect if (block, line) in lines else rect
    return list(lines.values())


def contains_run(tokens: list[str], target: list[str], length: int) -> list[int]:
    """Start positions in `tokens` where any `length` consecutive tokens of `target` occur."""
    windows = {tuple(target[i : i + length]) for i in range(len(target) - length + 1)}
    return [i for i in range(len(tokens) - length + 1) if tuple(tokens[i : i + length]) in windows]


def redact_page(page: pymupdf.Page) -> None:
    """Black out residential addresses on the rendered page, using the same rule as the text
    redaction (utils/redaction.py).

    Works on the in-memory page only; the PDF file is never written. If any part of an address
    is still readable afterwards, the page is refused rather than shown.
    """
    addresses = find_residential_addresses(page.get_text())
    if not addresses:
        return
    words, tokens, owners = page_words(page)
    for address in addresses:
        target = tokenize(address)
        for start in contains_run(tokens, target, len(target)):
            for rect in line_rects(words, set(owners[start : start + len(target)])):
                page.add_redact_annot(rect, fill=(0, 0, 0))
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE)

    remaining = tokenize(page.get_text())
    for address in addresses:
        if contains_run(remaining, tokenize(address), REDACTION_CHECK_TOKENS):
            raise AppException(
                "This page could not be shown because a residential address on it could not "
                "be redacted",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


def matched_words(tokens: list[str], owners: list[int], target: list[str]) -> set[int]:
    matcher = difflib.SequenceMatcher(None, tokens, target, autojunk=False)
    minimum = min(MIN_MATCH_TOKENS, len(target))
    found: set[int] = set()
    for block in matcher.get_matching_blocks():
        if block.size and block.size >= minimum:
            found.update(owners[block.a : block.a + block.size])
    return found


def render_page(
    page: pymupdf.Page,
    paragraphs: dict[int, list[str]],
    focus_index: int | None,
) -> tuple[bytes, int, int, int, bool]:
    # Redact first: applying redactions can remove overlapping drawings such as highlights.
    redact_page(page)
    words, tokens, owners = page_words(page)
    passage, focus = set(), set()
    for index, paragraph_tokens in paragraphs.items():
        if paragraph_tokens:
            (focus if index == focus_index else passage).update(
                matched_words(tokens, owners, paragraph_tokens)
            )

    passage_rects = line_rects(words, passage - focus)
    focus_rects = line_rects(words, focus)
    for rects, fill, opacity in ((passage_rects, PASSAGE_FILL, 0.3), (focus_rects, FOCUS_FILL, 0.35)):
        for rect in rects:
            page.draw_rect(rect + (-1, -1, 1, 1), color=None, fill=fill, fill_opacity=opacity, overlay=True)

    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(RENDER_ZOOM, RENDER_ZOOM))
    return (
        pixmap.tobytes("png"),
        pixmap.width,
        pixmap.height,
        len(passage_rects) + len(focus_rects),
        bool(focus_rects),
    )


def get_source_pages(request: SourcePagesRequest) -> SourcePagesData:
    allowed = {settings.chroma_collection_name, settings.chroma_revision_collection_name}
    if request.collection not in allowed:
        raise AppException("Unknown collection", status.HTTP_400_BAD_REQUEST)
    chunk = vector_repository.get_chunk(request.collection, request.chunk_id)
    if chunk is None:
        raise AppException(f"Chunk '{request.chunk_id}' not found", status.HTTP_404_NOT_FOUND)

    provenance = json.loads(chunk["provenance_json"])
    # Paragraph pieces of the chunk, each tied to the passage (document, pages) it comes from.
    pieces = [
        (passage_index, text)
        for passage_index, passage in enumerate(provenance)
        for text in chunk["text"][passage["text_start"] : passage["text_end"]].split("\n\n")
        if text.strip()
    ]
    paragraph_texts = [text for _, text in pieces]
    focus_index = find_focus_paragraph(
        paragraph_texts, cited_sentences(request.answer, request.source_id)
    )
    paragraphs = [tokenize(text) for text in paragraph_texts]

    # Each page is matched only against the text its own passage contributed. Otherwise a
    # superseded provision with similar wording on the same page (e.g. an original paragraph next
    # to its amended version) would be highlighted as if it were part of the selected revision.
    wanted: dict[tuple[str, int], dict[int, list[str]]] = {}
    for index, (passage_index, _) in enumerate(pieces):
        passage = provenance[passage_index]
        for page_number in range(passage["page_start"], passage["page_end"] + 1):
            wanted.setdefault((passage["document_id"], page_number), {})[index] = paragraphs[index]

    documents_by_id = {item.document_id: item for item in document_service.require_catalog().documents}
    pages = []
    for (document_id, page_number), page_paragraphs in list(wanted.items())[:MAX_PAGES]:
        document = documents_by_id.get(document_id)
        if document is None:
            raise AppException("The source document is no longer indexed", status.HTTP_404_NOT_FOUND)
        with pymupdf.open(document_service.get_pdf_path(document)) as pdf:
            image, width, height, highlighted, contains_focus = render_page(
                pdf[page_number - 1], page_paragraphs, focus_index
            )
        pages.append(
            SourcePage(
                document_id=document_id,
                document_title=document.title,
                filename=document.filename,
                page=page_number,
                image="data:image/png;base64," + base64.b64encode(image).decode("ascii"),
                width=width,
                height=height,
                highlighted_lines=highlighted,
                contains_focus=contains_focus,
            )
        )

    # Provenance pages come from whole paragraphs, but a chunk can start or end inside a
    # paragraph that runs onto another page. Pages with none of the chunk's text are left out,
    # unless no page could be highlighted at all.
    highlighted_pages = [page for page in pages if page.highlighted_lines]
    return SourcePagesData(
        chunk_id=request.chunk_id,
        focus_paragraph=paragraph_texts[focus_index] if focus_index is not None else None,
        pages=highlighted_pages or pages,
        omitted_pages=max(0, len(wanted) - MAX_PAGES),
    )
