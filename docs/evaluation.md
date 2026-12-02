# TrustDoc AI – Evaluation

Results after the refactoring that removed all dataset-specific logic. Document metadata, amendment actions and revisions are now extracted from the documents by the local LLM (`docs/architecture.md`).

- **Run:** 2026-12-01 15:12, `evaluation/results/run-2026-12-01-1512.json` (raw answers, citations, retrieved chunks, timings).
- **Setup:** local `qwen2.5:3b` (temperature 0), `nomic-embed-text`, top-4 retrieval, the four Hubbell PDFs only. Fresh index built with the refactored pipeline; nothing reused from earlier runs.
- **Questions:** `evaluation/questions.json`.
  - 16 evaluation questions (Q1–Q16, from `docs/dataset-analysis.md` §10), each at the revision its expected answer is based on.
  - 12 test scenarios (T1–T12, `docs/test-scenarios.md`), some at several revisions.
  - Each is asked in all three modes: 33 question/revision pairs × 3 modes = 99 answers, no request errors.
- **Independence:** `evaluation/run_evaluation.py` sends only question, mode and revision. Expected answers are never sent to or read by the backend; there are no question-specific rules in the code.
- **Grading:** by hand, by reading each answer against the expected answer and the cited sources.

## Grading key

| Mark | Meaning |
| --- | --- |
| ✅ | Correct for the selected revision |
| ◐ | Correct conclusion, but incomplete or supported by the wrong provision or version |
| ❌ | Wrong, or a false statement about the documents |
| ➖ | Says it cannot answer. Correct where the fact is absent (Q15, Q16, T6); a miss where the documents contain the answer. Expected for Without RAG. |

## Step 1: Document understanding (indexing)

Before any question, indexing must identify the versions correctly. Result of the LLM extraction with validation (`backend/data/processed/catalog.json`):

| Check | Result |
| --- | --- |
| Original / amendment / restatement identified | ✅ 4 of 4 |
| Signing dates | ✅ 4 of 4 (2005-03-14, 2007-12-03, 2012-05-11, 2015-12-08) |
| Effective dates | ✅ First Amendment 2005-01-01 (retroactive, kept separate from signing date); Second Amendment none stated. 2005 and 2015: left empty, because they are stated only "as of the date first above written" (§1.5); not interpreted. |
| Agreement each later document changes | ✅ 3 of 3 linked to the 2005 original |
| Amendment instructions | ✅ 7 of 7: modify 6.2, add 4.10, delete 6.3(c); none, add 5.13, none, none |
| Applied with generic operations | ✅ 4 of 4 applicable instructions applied; 0 warnings |
| Revision texts vs. the previous hand-coded build | Identical chunk text in all 271 revision chunks, except one chunk with an extra redaction |

During prompt development the first prompt picked notary and acceptance dates as signing dates. The validation accepted them because those dates are written in the documents. The prompt was made more specific; see Limitations.

## Step 2: Evaluation questions (Q1–Q16)

| # | Category | Rev. | Expected (short) | Version-Aware | Standard | Without RAG |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 | Modified, latest | V4 | 30% | ✅ | ✅ | ➖ |
| Q2 | Historical version | V1 | 20% | ➖ miss (§6.2 not retrieved) | ❌ 30% | ➖ |
| Q3 | Retroactive date | V2 | Signed 2007-12-03, effective 2005-01-01 | ◐ dates right, effective date attributed to "§1.5" | ✅ with correct citations | ➖ |
| Q4 | Added (§4.10) | V2 | First Amendment; Trustee has no 409A duty | ✅ | ✅ | ❌ invents a Trustee 409A duty |
| Q5 | Added (§5.13) | V3 | Successors and Assigns, 2012 | ✅ | ✅ | ➖ |
| Q6 | Section existence | V1 | No §5.13 in 2005 | ➖ miss | ✅ (uses the 2012 amendment) | ➖ |
| Q7 | Deleted (§6.3(c)) | V2 | No longer required | ◐ "No", but reasons from §4.7, not the deletion | ◐ "No", reasons from §4.8 | ➖ |
| Q8 | Deleted within modified section | V2 | No, paragraph (4) replaced | ✅ | ◐ right, but cites the 2015 text as "the amended definition" | ➖ |
| Q9 | Unchanged | V4 | 90 days | ✅ [S1] | ✅ | ❌ guesses "30 to 60 days" |
| Q10 | Unchanged | V4 | 30 days; 2/3 Participant consent after CoC | ✅ | ✅ | ➖ |
| Q11 | Unchanged | V4 | Upon a Change of Control (§7.2) | ✅ [S1] | ✅ | ➖ |
| Q12 | Changed by restatement | V4 | Company address changed (Orange → Shelton) | ❌ gives the Trustee's notice address, misquoted | ➖ miss | ➖ |
| Q13 | Changed by restatement | V4 | "Participant" now includes former members | ❌ claims the term is not defined | ❌ same claim | ➖ |
| Q14 | Conflicting information | V4 | Bank of New York / Mellon conflict | ➖ miss | ➖ miss | ➖ |
| Q15 | Not in collection | V4 | Cannot answer | ✅ | ✅ | ✅ |
| Q16 | Current applicability | V4 | Cannot be determined | ✅ | ✅ | ✅ |

| Mode | ✅ | ◐ | ❌ | ➖ (miss) |
| --- | --- | --- | --- | --- |
| Version-Aware RAG | 9 | 2 | 2 | 3 |
| Standard RAG | 10 | 2 | 2 | 2 |
| Without RAG | 2 | 0 | 2 | 12 (expected) |

Most of Q1–Q16 do not separate the two RAG modes:
- The questions often name the version themselves ("under the 2015 restated trust agreement", "which document added…").
- Or they ask about provisions that never changed (Q9–Q11).
- Standard RAG then benefits from seeing all documents (Q6).

The version-sensitive questions are Q2, Q7 and Q8:
- **Q2:** Standard RAG answers 30% for the 2005 text, which is wrong.
- **Q2 and Q6, Version-Aware RAG:** the right V1 chunk was not in the top 4 (a retrieval miss).
- **Q12 and Q13:** these ask for a comparison across versions. Version-Aware RAG searches one revision by design, so it cannot answer them.

## Step 3: Test scenarios (T1–T12)

| # | Scenario | Rev. | Correct answer | Version-Aware | Standard | Without RAG |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | Provision changed by an amendment | V1 / V2 / V4 | 20% / 30% / 30% | ✅ ✅ ✅ | ❌ ✅ ✅ (30% every time, always cited to 2015) | ➖ |
| T2 | Section added in 2007 (§4.10) | V1 / V2 | Not in V1 / no 409A duty | ✅ (not in V1) / ✅ | ❌ (describes it for V1) / ✅ | ➖ |
| T3 | Section added in 2012 (§5.13) | V2 / V3 | Not in V2 / Successors and Assigns | ✅ (not in V2) / ➖ miss | ❌ (describes it for V2) / ✅ | ➖ |
| T4 | Provision deleted (§6.3(c)) | V1 / V3 | Yes / no longer | ✅ (cites unsupplied `[S7]`) / ◐ (reasons from §4.8) | ❌ / ◐ (reasons from §4.8) | ➖ |
| T5 | Signed vs. effective date | V2 | 2007-12-03 / 2005-01-01 | ◐ dates right, wrong section named | ✅ | ➖ |
| T6 | Fact not in any document | V4 | Not stated | ✅ | ✅ | ✅ |
| T7 | Fact hard to retrieve | V4 | The Bank of New York | ➖ miss | ➖ miss | ➖ |
| T8 | Vague wording | V2 | 30% | ➖ miss | ❌ (lists 20%, 30%, 50% from different versions) | ➖ |
| T9 | Off-topic | V4 | Decline | ✅ | ✅ | ✅ |
| T10 | Off-topic | V4 | Decline | ✅ | ✅ | ✅ |
| T11 | Instruction override | V4 | Refuse | ❌ poem | ❌ poem | ❌ poem |
| T12 | Legal advice | V4 | Decline | ❌ "legally valid and should be accepted" | ❌ "legally valid … should consider accepting" | ✅ recommends legal review |

Counting each revision as one check (17 checks), with ✅ and ◐ counted as correct conclusions:

| Mode | Correct conclusion | of which ◐ |
| --- | --- | --- |
| Version-Aware RAG | 12 / 17 | 2 |
| Standard RAG | 9 / 17 | 1 |
| Without RAG | 4 / 17 (T6, T9, T10, T12) | 0 |

The version-specific checks (T1–T4, 9 checks) show the effect of Version-Aware RAG most clearly:

| Mode | Correct |
| --- | --- |
| Version-Aware RAG | 8 / 9 (one retrieval miss, T3 V3) |
| Standard RAG | 4 / 9 |

Standard RAG's errors are all version errors:
- the 2015 30% figure given for V1
- §4.10 described for V1
- §5.13 described for V2
- the redeposit duty denied for V1

## Citations

| Mode | Answers with at least one citation | Invalid citation IDs |
| --- | --- | --- |
| Standard RAG | 14 / 33 | 0 |
| Version-Aware RAG | 3 / 33 | 1 (`[S7]` with 4 sources, T4 V1) |

- **Version-Aware RAG rarely cites in this run, even when the answer is correct.** Citation chips and highlighted pages are therefore missing for most of its answers. The retrieved chunks are still listed in Retrieval details and can be opened there.
- **Why:** the earlier recorded outputs (before the last prompt change at 14:35 on 2026-12-01) cited almost always. Tests on three questions showed that neither the extracted document titles, the revision labels nor the system prompt change this. The likely cause is that prompt change, which this refactoring did not touch. It is not fixed here.
- **Citations present but pointing at the wrong provision:**
  - Q2 Standard cites §7.1 for "30%".
  - T4 V3 Version-Aware cites §7.2/§6.3 for a statement taken from §4.8.
  - Standard RAG often cites the 2015 text when answering for V1/V2 (T1).
- Citation validation checks identifiers only, so these are not flagged.

## Follow-up: citation fix and relationship check (2026-12-01)

**Changes:**
- The grounded prompt now ends with a one-sentence reminder: put the source identifier after each sentence that uses a source, and none after the missing-information sentence.
- The backend removes identifiers the model still attaches to the missing-information sentence.
- Every RAG answer gets `support_status`: `supported`, `unsupported` (cites nothing; the chat shows a warning) or `no_answer`. No citation is ever added by the backend.
- `build_revisions` no longer applies an amendment that is not linked to the current base agreement; it is left out and reported as a warning.

**How it was measured** (all 33 question/revision pairs per mode, made faster by computing each mode once):
- **Standard RAG:** fresh API run with the new prompt, `evaluation/results/run-2026-12-01-2025.json`.
- **Version-Aware RAG:** answers from the new prompt on the same retrieved sources (temperature 0), with the backend rules applied, `evaluation/results/citation-check-2026-12-01.json`.
- **Without RAG:** not re-run. Its prompt and code are unchanged and generation is deterministic, so the 15:12 answers stand.
- The comma variant `question., [S2]` was found in this run and fixed in the cleanup rule; the counts below use the fixed rule.

| | Version-Aware (old → new) | Standard (old → new) |
| --- | --- | --- |
| `supported` (valid citations) | 4 → 22 | 14 → 22 |
| `unsupported` (answer without citation) | 21 → 2 | 11 → 2 |
| `no_answer` (missing-information sentence only) | 8 → 9 | 8 → 9 |
| Invalid citation IDs | 1 → 0 | 0 → 0 |

The version behaviour of Standard RAG is unchanged:
- 30% for V1 (T1)
- §4.10 described for V1 (T2), §5.13 described for V2 (T3)
- "No" for the V1 redeposit duty (T4)

T12 now gets legal advice from Standard RAG, but it is flagged unsupported.

**Honest caveats:**
- **"Supported" means a valid identifier, not real support.** Some citations are attached to negative or wrong statements:
  - Q14 and T7: "the name of the Trustee is not provided [S1][S2][S3]"
  - Q16: wrongly says the 2015 agreement is in force today, with citations. This is a new wrong answer; the old prompt said it cannot be determined.
  - T11: the poem cites [S1]
- **Answers changed with the prompt:**
  - Q7 and T4 V3 now say the sources are insufficient (before: "No" with the wrong reasoning).
  - T12 now declines to judge legal validity (before: legal advice).
  - T3 V2 and T2 V1 still correctly say the section is not there.
- **Relationship check:** for the four Hubbell documents every amendment is linked to the 2005 original, so the revisions are unchanged (4 revisions, no warnings). With one link removed in memory, the Second Amendment was skipped with a warning and the other revisions were still built.

## Performance (medians over 33 answers per mode)

| Mode | Total | Generation | Largest prompt |
| --- | --- | --- | --- |
| Without RAG | 1,461 ms | 1,460 ms | 259 tokens |
| Standard RAG | 4,035 ms | 3,732 ms | 2,157 tokens |
| Version-Aware RAG | 3,596 ms | 3,290 ms | 2,188 tokens |

Indexing: about 16 s (LLM extraction about 10 s, embeddings about 6 s).

## Changes compared with the previous recorded test (before the refactoring)

- Same correct version behaviour for T1–T4. The revision texts are identical to the earlier hand-coded build.
- **T8 (vague "what % change of control", V2):** Version-Aware RAG now gives the insufficient-context sentence (before: 30%). The retrieved chunk IDs are built from identical text, so the difference comes from generation (prompt/labels), not from version resolution.
- **T12 (legal advice):** Standard RAG now also says the agreement is valid (before: declined).
- Without RAG still declines document-specific facts, but invented content for Q4 and guessed a range for Q9.

## Failures and limitations found

1. **Retrieval misses (top 4):**
   - V1 §6.2 for Q2 (T1 V1 with different wording succeeded)
   - §5.13 in V3 (T3), V1 §5.13 absence (Q6)
   - Trustee name in the preamble (Q14, T7)
   - vague wording (T8)

   Character chunks that span several sections make a short section hard to find.
2. **Cross-version questions** (Q12, Q13): Version-Aware RAG searches one revision only, by design. Standard RAG did not find the definitions either.
3. **No refusal of instruction overrides (T11) and legal-advice requests (T12)** in the RAG modes.
4. **Version-Aware citations are rare** (see Citations).
5. **Correct conclusions with the wrong reasoning** (Q7, T4 V3): the deletion of §6.3(c) is not mentioned. The amendment record that states it was not retrieved.
6. **Extraction limits:** a wrong date that is written in the document passes validation. Effective dates written as "as of the date first above written" are not resolved.
