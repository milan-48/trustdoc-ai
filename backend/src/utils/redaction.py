import re

# Notary acknowledgments in filed agreements record where each signatory lives ("... being by me
# duly sworn, said that he resides at <address>; that he is ..."). Home addresses are personal
# data and irrelevant to trust questions, so they are redacted from the processed text before
# chunking and embedding, and from rendered page images. The original PDFs are never modified.
#
# The rule is the wording of the acknowledgment formula, not a list of known addresses, so it
# works for any document. It is deliberately broad: an address given as where a signatory
# "resides" is redacted even if it is an office address. Blank forms ("resides at ______") are
# left alone because nothing personal is written there.
RESIDENCE_RE = re.compile(r"\b(?:resides|residing) at ([^;]{3,150}?);")
BLANK_FORM_RE = re.compile(r"^[_\s]*$")

REDACTION_PLACEHOLDER = "[residential address redacted]"


def find_residential_addresses(text: str) -> list[str]:
    """Addresses written in a "resides at ...;" clause, in order of appearance."""
    text = " ".join(text.split())
    return [
        match.group(1).strip()
        for match in RESIDENCE_RE.finditer(text)
        if not BLANK_FORM_RE.match(match.group(1)) and match.group(1).strip() != REDACTION_PLACEHOLDER
    ]


def redact_residential_addresses(paragraphs: list[dict]) -> int:
    redacted = 0
    for paragraph in paragraphs:
        for address in find_residential_addresses(paragraph["text"]):
            redacted += paragraph["text"].count(address)
            paragraph["text"] = paragraph["text"].replace(address, REDACTION_PLACEHOLDER)
    return redacted
