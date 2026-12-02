import re
from pathlib import Path

import pymupdf

# The PDFs are Chrome "print to PDF" captures of SEC EDGAR pages. Chrome adds a timestamp,
# the page title, the URL and an "n/N" counter to every page; none of it is document text.
BROWSER_TIMESTAMP_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{2}, \d{1,2}:\d{2} [AP]M$")
BROWSER_URL_RE = re.compile(r"^(https?://)?(www\.)?sec\.gov/\S*$")
PAGE_COUNTER_RE = re.compile(r"^(\d+)/(\d+)$")

# EDGAR prefixes HTML exhibits with an index line such as
# "EX-10.19 9 hubb-20151231xex1019.htm EXHIBIT 10.19"; it is filing metadata, not text.
EDGAR_INDEX_LINE_RE = re.compile(r"^EX-[\d.]+\s+\d+\s+\S+\.(htm|txt)\b")

# Older EDGAR filings are plain text wrapped in SGML tags with "<PAGE>" separators; newer ones
# are HTML. The format is detected from these tags, because the two layouts need different
# rules for rejoining paragraphs split by page breaks.
SGML_TAG_RE = re.compile(r"^</?(DOCUMENT|TYPE|SEQUENCE|FILENAME|DESCRIPTION|TEXT|PAGE)>")
# Printed filing page numbers: "1", "18", "A-1", "A-1-1", "E-2".
FILING_PAGE_NUMBER_RE = re.compile(r"^(\d{1,3}|[A-Z](-\d+){0,2})$")

# Lines that always begin a new paragraph, so a page break before them is never "rejoined".
STRUCTURAL_START_RE = re.compile(
    r"^(\d{1,2}\.(\d{1,2})?\.?\s|\(\w{1,4}\)|Exhibit [A-Z]|IN WITNESS WHEREOF|WHEREAS|NOW, THEREFORE)"
)


class PdfExtractionError(Exception):
    pass


def detect_source_format(pdf: pymupdf.Document) -> str:
    """"text" for a plain-text SGML filing, "html" otherwise."""
    for page in pdf:
        if any(SGML_TAG_RE.match(line.strip()) for line in page.get_text().split("\n")):
            return "text"
    return "html"


def extract_paragraphs(pdf_path: Path) -> list[dict]:
    """Return cleaned paragraphs as {"text", "page_start", "page_end"} using physical PDF pages."""
    paragraphs: list[dict] = []

    with pymupdf.open(pdf_path) as pdf:
        source_format = detect_source_format(pdf)
        page_count = pdf.page_count
        for page_number, page in enumerate(pdf, start=1):
            for block in clean_page_blocks(page, page_number, page_count):
                add_block(paragraphs, block, page_number, source_format)

    if not paragraphs:
        raise PdfExtractionError(f"No text could be extracted from {pdf_path.name}")
    return paragraphs


def clean_page_blocks(page: pymupdf.Page, page_number: int, page_count: int) -> list[dict]:
    """Remove browser, EDGAR and filing-page noise from one page, keeping PyMuPDF's paragraph blocks."""
    raw_blocks = [block[4] for block in page.get_text("blocks") if block[6] == 0]

    # Flatten to (block_index, line) so markers can be matched across block boundaries.
    lines: list[tuple[int, str]] = []
    for block_index, block_text in enumerate(raw_blocks):
        if page_number == 1 and EDGAR_INDEX_LINE_RE.match(block_text.strip()):
            continue
        for line in block_text.split("\n"):
            lines.append((block_index, line.replace("\xa0", " ").rstrip()))

    kept: list[tuple[int, str]] = []
    timestamps_found = 0
    counter_found = False
    skip_title_line = False
    for block_index, line in lines:
        stripped = line.strip()
        if skip_title_line:
            # Chrome prints the page title directly under the timestamp.
            skip_title_line = False
            continue
        if not stripped:
            continue
        if BROWSER_TIMESTAMP_RE.match(stripped):
            timestamps_found += 1
            skip_title_line = True
            continue
        if BROWSER_URL_RE.match(stripped):
            continue
        counter = PAGE_COUNTER_RE.match(stripped)
        if counter and (int(counter.group(1)), int(counter.group(2))) == (page_number, page_count):
            counter_found = True
            continue
        kept.append((block_index, line))

    # Fail loudly rather than index a page whose layout differs from what the cleaning expects.
    if timestamps_found != 1 or not counter_found:
        raise PdfExtractionError(
            f"Unexpected browser header/footer layout on PDF page {page_number}"
        )

    # A printed filing page number sits directly before a "<PAGE>" separator (or the closing
    # SGML tags) or at the end of the PDF page; anywhere else a bare number could be real text, so it is kept.
    removable = set()
    for index, (_, line) in enumerate(kept):
        if not FILING_PAGE_NUMBER_RE.match(line.strip()):
            continue
        next_line = kept[index + 1][1].strip() if index + 1 < len(kept) else None
        if next_line is None or SGML_TAG_RE.match(next_line):
            removable.add(index)

    blocks: list[dict] = []
    follows_page_break = True
    current_block_index = None
    for index, (block_index, line) in enumerate(kept):
        # A filing page break can sit inside one PyMuPDF block; the text after it starts a new block.
        if index in removable or SGML_TAG_RE.match(line.strip()):
            follows_page_break = True
            current_block_index = None
            continue
        if block_index != current_block_index or not blocks:
            blocks.append({"lines": [], "follows_page_break": follows_page_break})
            current_block_index = block_index
            follows_page_break = False
        blocks[-1]["lines"].append(line)

    return blocks


def unwrap_lines(lines: list[str]) -> str:
    """Join visually wrapped lines into one paragraph string without changing the wording."""
    text = ""
    for line in lines:
        part = " ".join(line.split())
        if not part:
            continue
        if not text:
            text = part
        elif text.endswith("-") and not text.endswith(" -"):
            # A line ending in a hyphen is a wrapped compound word such as "non-\nemployee".
            text += part
        else:
            text += " " + part
    return text


def add_block(paragraphs: list[dict], block: dict, page_number: int, source_format: str) -> None:
    text = unwrap_lines(block["lines"])
    if not text:
        return

    if paragraphs and continues_previous(paragraphs[-1]["text"], block, text, source_format):
        paragraphs[-1]["text"] += " " + text
        paragraphs[-1]["page_end"] = page_number
        return

    paragraphs.append({"text": text, "page_start": page_number, "page_end": page_number})


def continues_previous(previous_text: str, block: dict, text: str, source_format: str) -> bool:
    if STRUCTURAL_START_RE.match(text):
        return False
    # Paragraphs in these agreements do not start with a lowercase word, so one that does
    # is the remainder of a sentence split by a page or block boundary.
    if text[0].islower():
        return True
    # In the plain-text filing, paragraphs start indented. An unindented block right after a
    # page break, following text without closing punctuation, is a sentence split by the break.
    first_line = block["lines"][0]
    return (
        source_format == "text"
        and block["follows_page_break"]
        and not first_line[:1].isspace()
        and not previous_text.rstrip().endswith((".", ":", ";"))
    )


def format_cleaned_text(paragraphs: list[dict]) -> str:
    """Readable dump of the cleaned paragraphs with their PDF page ranges, for inspection."""
    lines = []
    for paragraph in paragraphs:
        start, end = paragraph["page_start"], paragraph["page_end"]
        pages = f"p.{start}" if start == end else f"p.{start}-{end}"
        lines.append(f"[{pages}] {paragraph['text']}")
    return "\n\n".join(lines) + "\n"
