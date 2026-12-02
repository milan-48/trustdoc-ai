from langchain_core.prompts import PromptTemplate

# Prompts used at indexing time to let the local LLM read document metadata and amendment
# instructions from the documents themselves. They describe document kinds in general terms and
# contain no facts about any particular trust; every answer is validated against the text in
# services/extraction_service.py before it is used.

EXTRACTION_SYSTEM_PROMPT = """You extract facts from trust documents and answer only with JSON. Use only information written in the text you are given. Never guess."""

DOCUMENT_METADATA_PROMPT = PromptTemplate.from_template("""You read the beginning and the signature part of one trust document and return facts about it as JSON.

Return exactly these keys:
- "document_type": "original" if it establishes a new trust agreement, "amendment" if it amends only some provisions of an existing agreement, "restatement" if it amends and restates an existing agreement in its entirety.
- "title": the document title as written at the top of the document.
- "signed_date": the date as of which the document itself is made, entered into or executed, as YYYY-MM-DD. Take it from the opening sentence of the document; only if the opening sentence has no date, take it from the "IN WITNESS WHEREOF" sentence. Never use the date of a notary acknowledgment or the date another party accepted the document. Use null if there is no such date.
- "effective_date": the date the document states it is effective as of, as YYYY-MM-DD, or null if no date is written explicitly.
- "amended_agreement_date": for an amendment or restatement, the date of the existing trust agreement it amends or restates, as YYYY-MM-DD; null for an original agreement.
Use only dates that are written in the text. Do not guess.

Document text:
<<<
{text}
>>>

JSON:""")

AMENDMENT_INSTRUCTION_PROMPT = PromptTemplate.from_template("""Below is one numbered instruction from an amendment to a trust agreement. Decide what the instruction does to the text of the agreement and return JSON.

Return exactly these keys:
- "action": one of
  "add" - the instruction adds a new section to the agreement;
  "modify" - the instruction substitutes, replaces or rewrites existing text of a section;
  "delete" - the instruction deletes a section or part of a section;
  "none" - the instruction does not change the text of any section (for example it explains terms, gives representations or warranties, or confirms that the agreement remains in effect).
- "target_section": the number of the section that is added, modified or deleted, exactly as written in the instruction, including a subsection letter if one is named. A section number contains a dot, for example "4.2" or "3.1(b)". The number at the very start of the instruction is the instruction's own number, not a section number. Use null when action is "none".

Instruction:
<<<
{text}
>>>

JSON:""")


def build_document_metadata_prompt(text: str) -> str:
    return DOCUMENT_METADATA_PROMPT.format(text=text)


def build_instruction_prompt(text: str) -> str:
    return AMENDMENT_INSTRUCTION_PROMPT.format(text=text)
