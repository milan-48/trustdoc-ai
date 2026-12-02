# Document understanding at indexing time. The local LLM (through LangChain and the shared
# inference lock) reads each document's opening and signature part, and each numbered amendment
# instruction, and answers in JSON. Nothing it returns is trusted as is: every value is checked
# against the document text, and a value that cannot be verified is dropped and reported as a
# warning instead of being guessed.
import json
import re
from datetime import date

from src.prompts import extraction_prompts
from src.services import ollama_service, structure_service

DOCUMENT_TYPES = ("original", "amendment", "restatement")
ACTIONS = ("add", "modify", "delete", "none")

# Characters of the document opening and of the signature part shown to the model. Together with
# the instructions they stay well inside the generation context (OLLAMA_NUM_CTX).
OPENING_CHARS = 3000
EXECUTION_CHARS = 1500

MONTHS = {
    name: number
    for number, name in enumerate(
        ["january", "february", "march", "april", "may", "june", "july", "august",
         "september", "october", "november", "december"],
        start=1,
    )
}
MONTH = "(" + "|".join(MONTHS) + ")"
# "March 14, 2005", "14th day of March, 2005" and "14 March 2005".
DATE_PATTERNS = [
    (re.compile(MONTH + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", re.IGNORECASE), (2, 1, 3)),
    (re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+day\s+of\s+" + MONTH + r",?\s+(\d{4})", re.IGNORECASE), (1, 2, 3)),
    (re.compile(r"(\d{1,2})\s+" + MONTH + r",?\s+(\d{4})", re.IGNORECASE), (1, 2, 3)),
]
SECTION_REFERENCE_RE = re.compile(r"(?<![\d.])\d{1,2}\.\d{1,2}(?![\d])")
TOKEN_RE = re.compile(r"[a-z0-9]+")


def dates_in_text(text: str) -> set[str]:
    """Every calendar date written in the text, as ISO strings."""
    found = set()
    for pattern, (day_group, month_group, year_group) in DATE_PATTERNS:
        for match in pattern.finditer(text):
            try:
                found.add(
                    date(
                        int(match.group(year_group)),
                        MONTHS[match.group(month_group).lower()],
                        int(match.group(day_group)),
                    ).isoformat()
                )
            except ValueError:
                continue
    return found


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def appears_in(phrase: str, text: str) -> bool:
    """Whether the phrase occurs in the text, ignoring case, punctuation and quotes."""
    phrase_tokens, text_tokens = tokens(phrase), tokens(text)
    width = len(phrase_tokens)
    return width > 0 and any(
        text_tokens[i : i + width] == phrase_tokens for i in range(len(text_tokens) - width + 1)
    )


async def ask_model(prompt: str) -> dict | None:
    result = await ollama_service.generate_response(
        prompt, extraction_prompts.EXTRACTION_SYSTEM_PROMPT, json_format=True
    )
    try:
        answer = json.loads(result.text)
    except json.JSONDecodeError:
        return None
    return answer if isinstance(answer, dict) else None


def extraction_excerpt(paragraphs: list[dict]) -> str:
    """The opening of the document (title, parties, recitals) and the start of its signature part,
    where titles and dates are written."""
    opening, length = [], 0
    for paragraph in paragraphs:
        if structure_service.EXECUTION_RE.match(paragraph["text"]) or length >= OPENING_CHARS:
            break
        opening.append(paragraph["text"])
        length += len(paragraph["text"])
    execution = next(
        (
            "\n\n".join(p["text"] for p in paragraphs[index:])
            for index, paragraph in enumerate(paragraphs)
            if structure_service.EXECUTION_RE.match(paragraph["text"])
        ),
        "",
    )
    return "\n\n".join(opening)[: OPENING_CHARS + 500] + "\n\n[...]\n\n" + execution[:EXECUTION_CHARS]


def checked_date(answer: dict, key: str, label: str, written: set[str], warnings: list[str]) -> str | None:
    value = answer.get(key)
    if value is None:
        return None
    if isinstance(value, str) and value in written:
        return value
    warnings.append(f"The model's {label} ({value}) is not written in the document; left empty.")
    return None


async def extract_document_metadata(filename: str, paragraphs: list[dict]) -> dict:
    """Document type, title and dates read by the LLM, each kept only if the text supports it."""
    full_text = "\n\n".join(paragraph["text"] for paragraph in paragraphs)
    answer = await ask_model(
        extraction_prompts.build_document_metadata_prompt(extraction_excerpt(paragraphs))
    )
    warnings: list[str] = []
    if answer is None:
        answer = {}
        warnings.append("The model did not return valid JSON for the document metadata.")

    document_type = answer.get("document_type")
    if document_type not in DOCUMENT_TYPES:
        warnings.append(f"Document type could not be determined (model answered {document_type!r}).")
        document_type = None

    title = answer.get("title")
    if not isinstance(title, str) or not appears_in(title, full_text):
        # A title the text does not contain would be invented; the filename is shown instead.
        warnings.append("The model's title was not found in the document; the filename is used.")
        title = filename.rsplit(".", 1)[0]

    written = dates_in_text(full_text)
    amended_agreement_date = checked_date(
        answer, "amended_agreement_date", "date of the amended agreement", written, warnings
    )
    if document_type == "original":
        amended_agreement_date = None
    elif document_type and amended_agreement_date is None:
        warnings.append(f"The agreement that this {document_type} changes could not be identified.")

    return {
        "document_type": document_type,
        "title": title,
        "signed_date": checked_date(answer, "signed_date", "signing date", written, warnings),
        "effective_date": checked_date(answer, "effective_date", "effective date", written, warnings),
        "amended_agreement_date": amended_agreement_date,
        "warnings": warnings,
    }


def describe_action(action: str | None, target: str | None) -> str:
    if action == "none":
        return "Changes no section"
    if action is None:
        return "Action could not be determined"
    verb = {"add": "Adds", "modify": "Modifies", "delete": "Deletes"}[action]
    return f"{verb} Section {target}"


def check_instruction(answer: dict | None, text: str) -> tuple[str | None, str | None, str | None]:
    """Validate the model's (action, target) against the instruction text.

    Returns (action, target_section, note). A target must look like a section number and be
    named in the instruction itself; otherwise the action is left undetermined.
    """
    if answer is None:
        return None, None, "The model did not return valid JSON."
    action = answer.get("action")
    if action not in ACTIONS:
        return None, None, f"Unknown action {action!r}."
    if action == "none":
        return "none", None, None

    target = str(answer.get("target_section") or "").replace("Section", "").replace(" ", "").strip()
    match = structure_service.TARGET_RE.match(target)
    named = match and re.search(rf"(?<![\d.]){re.escape(match.group(1))}(?!\d)", text)
    if match and match.group(2) and named:
        named = f"({match.group(2)})" in text
    if not named:
        if not SECTION_REFERENCE_RE.search(text):
            # The instruction names no section at all, so it cannot change one.
            return "none", None, f"The model answered {action!r}, but the instruction names no section."
        return None, None, f"The model's target {answer.get('target_section')!r} is not named in the instruction."
    return action, target, None


async def extract_instructions(paragraphs: list[dict]) -> list[dict]:
    """Action and target section of every numbered instruction of an amendment."""
    instructions = []
    for item in structure_service.split_instructions(paragraphs):
        text = "\n\n".join(paragraph["text"] for paragraph in item["paragraphs"])
        answer = await ask_model(extraction_prompts.build_instruction_prompt(text))
        action, target, note = check_instruction(answer, text)
        instructions.append(
            {
                "instruction": item["instruction"],
                "action": action,
                "target_section": target,
                "description": describe_action(action, target),
                "status": "pending",
                "note": note,
                "page_start": item["paragraphs"][0]["page_start"],
                "page_end": item["paragraphs"][-1]["page_end"],
            }
        )
    return instructions
