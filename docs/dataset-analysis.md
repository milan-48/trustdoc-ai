# Hubbell Trust Dataset – Technical Analysis

Analysis of the four Hubbell Incorporated trust documents in `dataset/hubbell/`, prepared before designing ingestion, chunking, embeddings, or retrieval. Nothing in this document has been implemented.

## 0. Method and Conventions

**How the documents were inspected**

- Text was extracted page by page with macOS's built-in PDFKit (a throwaway Swift script outside the repo). No dependencies were installed.
- The 2005 and 2015 agreement bodies were compared with a word-level diff (Python standard library `difflib`) after removing browser headers/footers and page markers. The amended provisions (4.10, 5.13, 6.2) were also diffed against the amendment text.
- Selected pages were rendered to images to confirm that formatting issues exist in the published page and are not extraction artifacts.
- SHA-256 checksums of all four PDFs were taken before the analysis and re-verified afterwards: the original files are unchanged.

**Page numbers**

- **"p."** always means the **PDF page** (1-based, as shown in the browser footer `n/N`).
- Where useful, **"filing p."** gives the page number printed in the original SEC filing, which differs from the PDF page.

**Labels**

- ✅ **Verified** – stated in the document text (exact quotes provided where it matters).
- ⚠️ **Interpretation / assumption** – a reasonable reading, but not stated in the documents.
- ❓ **Unknown** – cannot be determined from this collection.

**Important caveat:** The 2015 restated agreement is the latest document in the collection. That does **not** mean it is the currently applicable trust agreement. Later amendments, restatements, trustee changes, or termination may exist outside this collection (❓).

---

## 1. Collection Summary

| # | Filename | Document | PDF pages | Execution date | Stated effective date | Type |
|---|---|---|---|---|---|---|
| 1 | `01 – Original Trust Agreement (2005).pdf` | Hubbell Incorporated Grantor Trust for Non-Employee Director Plans – Trust Agreement (SEC Exhibit 10.10) | 25 | As of March 14, 2005 | March 14, 2005 (§1.5, by reference to the date first written) | Original agreement |
| 2 | `02 – First Amendment (2007).pdf` | First Amendment to Hubbell Incorporated Grantor Trust for Non-Employee Director Plans (Exhibit 10.10.1) | 3 | December 3, 2007 (Company); accepted by Trustee February 1, 2008 | **January 1, 2005** (retroactive) | Amendment |
| 3 | `03 – Second Amendment (2012).pdf` | Second Amendment to Hubbell Incorporated Grantor Trust for Non-Employee Director Plans Trust Agreement (Exhibit 10.10.2) | 1 | May 11, 2012 | Not explicitly stated | Amendment |
| 4 | `04 – Restated Trust Agreement (2015).pdf` | Hubbell Incorporated Grantor Trust for Non-Employee Director Plans Trust Agreement, amending and restating the 2005 agreement (Exhibit 10.19) | 33 | As of December 8, 2015 | December 8, 2015 (§1.5, by reference to the date first written) | Amended and restated agreement |

All four relate to the **same trust**: the "HUBBELL INCORPORATED GRANTOR TRUST FOR NON-EMPLOYEE DIRECTOR PLANS" ✅.

---

## 2. Document Profiles

### 2.1 Original Trust Agreement (2005)

- **Filename:** `01 – Original Trust Agreement (2005).pdf`
- **Title:** "HUBBELL INCORPORATED GRANTOR TRUST FOR NON-EMPLOYEE DIRECTOR PLANS / TRUST AGREEMENT", SEC Exhibit 10.10 ✅ (p.1)
- **Source:** Browser capture of the plain-text EDGAR filing `y06489exv10w10.txt`, accession 0000950123-05-003116 ✅ (from the URL in the page footer)
- **Pages:** 25 PDF pages. The original filing has its own page numbers (1–25 for the body, then exhibit pages A-1, A-1-1, … E-2).
- **Execution date:** "made and entered into as of the 14th day of March, 2005" ✅ (p.1). Notary acknowledgments: Richard W. Davies on March 11, 2005 and John V. Stenerson on March 14, 2005 ✅ (p.18).
- **Effective date:** §1.5 "This Trust Agreement shall be effective as of the date and year first above written." ✅ (p.4), i.e. March 14, 2005.
- **Type:** Original agreement.
- **Parties** ✅:
  - Company: HUBBELL INCORPORATED, "a corporation organized under the laws of the State of Connecticut"
  - Trustee: THE BANK OF NEW YORK, "a New York banking corporation"
  - Signatories: Richard W. Davies (Vice President, General Counsel and Secretary), attested by James H. Biggart (Vice President and Treasurer); for the Trustee, John V. Stenerson (VP), attested by Ellen R. Whalen (VP) (pp.17–18)
  - Roles defined but not named: Participants (non-employee directors), Beneficiaries, Administrator, Recordkeeper
- **Purpose** ✅ (recitals, pp.1–2):
  - The Company maintains Plans "as unfunded plans maintained for the purpose of providing deferred compensation for non-employee directors".
  - The trust fund is "to aid the Company in meeting its obligations to make payments of Benefits to Participants and Beneficiaries under the Plans and to assure that such obligations are met after a Change of Control".
  - The assets remain "subject to the claims of the Company's creditors".
  - It is intended to be a "grantor trust" under Code §§671–679, with no Plan deemed funded under ERISA.
  - The trust is "initially … revocable but shall become irrevocable upon the occurrence of a Change of Control".
  - The two Plans (§1.1(n)) are the Hubbell Incorporated Amended and Restated Retirement Plan for Directors and the Amended and Restated Deferred Compensation Plan for Directors.
  - The fee schedule calls it a "rabbi trust" (Exhibit E, p.25).
- **Structure:** 8 numbered articles, 44 numbered sections, and Exhibits A, A-1, A-2, B-1, B-2, C, D, E (see §3).
- **Text:** Fully extractable on every page; no scanned images.
- **Issues:** See §4.2.

### 2.2 First Amendment (2007)

- **Filename:** `02 – First Amendment (2007).pdf`
- **Title:** "FIRST AMENDMENT TO HUBBELL INCORPORATED GRANTOR TRUST FOR NON-EMPLOYEE DIRECTOR PLANS", Exhibit 10.10.1 ✅ (p.2)
- **Source:** EDGAR HTML `y49936exv10w10w1.htm`, accession 0000950123-08-002047 ✅ (URL). ⚠️ The accession number indicates a filing made in 2008.
- **Pages:** 3. Page 1 contains only the browser header (255 characters); the content is on pp.2–3.
- **Execution date:** Signed by the Company "this 3rd day of December, 2007" ✅. The Trustee's acceptance is dated "February 1, 2008" ✅ (p.3).
- **Effective date:** "the Trust Agreement is hereby amended effective as of January 1, 2005" ✅ (p.2). This is **retroactive**: it predates both the Company's signature (December 3, 2007) and the original agreement's own date (March 14, 2005).
- **Type:** Amendment, made under §7.1 "prior to a Change of Control by the Company with the written consent of the Trustee" ✅ (p.2).
- **Stated reason:** "to reflect certain amendments to the plans covered by the Trust as necessary to comply with Section 409A of the Internal Revenue Code" ✅ (p.2).
- **Parties:** Hubbell Incorporated (Richard W. Davies, V.P., General Counsel & Secretary) and The Bank of New York as Trustee (Elizabeth Baulch, Vice President) ✅ (p.3).
- **Structure:** Recitals followed by three numbered amendment instructions:
  1. Substitute the Change of Control definition in §6.2
  2. Add §4.10
  3. Delete §6.3(c)
- **Text:** Extractable; no scanned images.

### 2.3 Second Amendment (2012)

- **Filename:** `03 – Second Amendment (2012).pdf`
- **Title:** "Second Amendment to Hubbell Incorporated Grantor Trust For Non-Employee Director Plans Trust Agreement", Exhibit 10.10.2 ✅ (p.1)
- **Source:** EDGAR HTML `lexhibit_10.102.htm`, accession 0001308179-12-000145 ✅ (URL). The EDGAR header reads "EX-10.102", while the document says "EXHIBIT 10.10.2".
- **Pages:** 1
- **Execution date:** "made this 11th day of May, 2012" ✅. Signed "as of the day and year first written above".
- **Effective date:** **Not explicitly stated.** ⚠️ Assumed effective on May 11, 2012, since no other date is given.
- **Type:** Amendment.
- **Parties** ✅:
  - HUBBELL INCORPORATED, signed by Richard W. Davies (Vice President, General Counsel)
  - "THE BANK OF NEW YORK MELLON, formerly known as The Bank of New York", signed by Peter H. Roberge (Vice President)
  - Recital: "The Bank of New York changed its name to The Bank of New York Mellon"
- **Context recited** ✅: the Agreement "was subsequently amended by the First Amendment, effective January 1, 2005". This independently confirms the First Amendment's retroactive date.
- **Structure:** Recitals and four numbered paragraphs. Only paragraph 2 changes the agreement text (adds §5.13).
- **Text:** Extractable; no scanned images.

### 2.4 Amended and Restated Trust Agreement (2015)

- **Filename:** `04 – Restated Trust Agreement (2015).pdf`
- **Title:** "HUBBELL INCORPORATED GRANTOR TRUST FOR NON-EMPLOYEE DIRECTOR PLANS TRUST AGREEMENT", Exhibit 10.19 ✅ (p.1)
- **Source:** EDGAR HTML `hubb-20151231xex1019.htm`, accession 0001628280-16-011342 ✅. ⚠️ Probably filed with Hubbell's FY2015 annual report (inferred from "20151231" in the filename).
- **Pages:** 33. Page 1 is header only. Filing page numbers run about one behind the PDF page in the body (e.g. PDF p.12 = filing p.11).
- **Execution date:** "made and entered into as of the 8th day of December, 2015" ✅ (p.2). Notary acknowledgments: James H. Biggart on December 10, 2015 and Peter H. Roberge on December 11, 2015 ✅ (p.25).
- **Effective date:** §1.5 "effective as of the date and year first above written" ✅ (p.6), i.e. December 8, 2015. The exhibit forms, however, say "as amended and restated as of [______], 2015", with the date left blank ✅ (pp.26–31).
- **Type:** Amendment and restatement: "This Trust Agreement amends and restates in its entirety the Hubbell Incorporated Grantor Trust for Non-Employee Director Plans Trust Agreement by and between the Company and the Trustee, dated as of March 14, 2005." ✅ (p.2)
- **Parties** ✅:
  - HUBBELL INCORPORATED, signed by James H. Biggart (Vice President, Treasurer), attested by Megan C. Preneta (Corporate Secretary and Assistant General Counsel)
  - "THE BANK OF NEW YORK, as TRUSTEE", signed by Peter H. Roberge (Vice President); attested by "Marianne R. Ruane", who is also listed as Notary Public (pp.24–26)
  - Note: the Trustee is named "THE BANK OF NEW YORK" throughout, even though the 2012 amendment records its renaming to The Bank of New York Mellon (see §7.4).
- **Purpose:** Same recitals as 2005 ✅.
- **Structure:** 8 articles, 46 numbered sections (the 2005 sections plus 4.10 and 5.13), Exhibits A–E.
- **Text:** Extractable; no scanned images. Sub-item lettering is wrong in several places on the published page (see §4.3).

---

## 3. Common Section Structure

The original (2005) and the restatement (2015) share the same article and heading structure ✅:

| Article | Heading | Sections (2005) | Sections (2015) |
|---|---|---|---|
| 1 | DEFINITIONS; ESTABLISHMENT OF TRUST | 1.1–1.5 | 1.1–1.5 |
| 2 | INVESTMENT AND ADMINISTRATION OF THE TRUST FUND | 2.1–2.2 | 2.1–2.2 |
| 3 | ACCOUNTS; CONTRIBUTIONS | 3.1–3.2 | 3.1–3.2 |
| 4 | PAYMENT OF BENEFITS | 4.1–4.9 | 4.1–**4.10** |
| 5 | CONCERNING THE TRUSTEE | 5.1–5.12 | 5.1–**5.13** |
| 6 | ENFORCEMENT; CHANGE OF CONTROL; CREDITORS | 6.1–6.3 (6.3 has (a), (b), (c)) | 6.1–6.3 (6.3 has (a), (b) only) |
| 7 | AMENDMENT, REVOCATION AND TERMINATION | 7.1–7.3 | 7.1–7.3 |
| 8 | MISCELLANEOUS PROVISIONS | 8.1–8.8 | 8.1–8.8 |
| – | Exhibits | A, A-1, A-2, B-1, B-2, C, D, E | A, A-1, A-2, B-1, B-2, C, D, E |

**Heading format:**
- Article headings are uppercase: `4. PAYMENT OF BENEFITS`
- Section headings are `N.N Title.` on their own line (2005 has one exception, `4.9.`)
- Subsections use `(a)`, `(b)`, …; definitions use `(a)`–`(v)`; clauses use `(i)`, `(ii)`, …
- §6.2 uses numbered paragraphs `(1)`–`(4)`

**Section sizes** (body text, words): median ~147, maximum ~950 (§1.1 Definitions), next largest §2.1 (~600), §6.2 (~460–530), §6.3 (~400–460).

The amendments are structured differently. They are numbered *instructions* ("1. By substituting …", "2. By adding …"), not sections of the agreement.

---

## 4. Extraction and Formatting Issues

### 4.1 Issues in all four PDFs

- **They are browser "print to PDF" captures of SEC EDGAR pages**, not the original executed documents (Creator metadata: Chrome). Text is extractable on every page; none of the documents is scanned.
- **Browser header/footer noise on every page:**
  - a timestamp line `11/30/26, 9:25 AM`
  - the page title
  - the full URL with a `?utm_source=chatgpt.com` tracking suffix, which extraction splits into stray `_` and `source=chatgpt.com` lines
  - a page counter `n/N`

  These must be stripped before chunking, or they will pollute embeddings and citations.
- **Header-only first pages:** p.1 of the First Amendment (255 characters) and p.1 of the 2015 restatement (278 characters) contain only the EDGAR header.
- **Sections cross page boundaries.** For example, 2005 §6.2 spans pp.13–14, and 2015 §6.2 spans pp.17–18. A provision can have a start page and an end page.
- **Signature, notary, and blank form content:** signature blocks, notary acknowledgments (including signatories' residential addresses), and blank exhibit forms (underscore lines) add noise. ⚠️ The residential addresses, although public, are personal data that a demo probably should not surface.

### 4.2 2005 Original (captured from a plain-text `.txt` filing)

- SGML wrapper tags at the top and bottom: `<DOCUMENT>`, `<TYPE>EX-10.10`, `<SEQUENCE>`, `<FILENAME>`, `<TEXT>`, `</TEXT>`, `</DOCUMENT>`.
- The original filing's `<PAGE>` markers and printed page numbers (`1`, `2`, … `A-1-1`, `E-2`) appear **in the middle of sentences**. For example, "Employee Retirement Income Security / 1 / `<PAGE>` / Act of 1974" (p.2).
- Text is hard-wrapped at about 80 characters. Sentences must be rejoined.
- Two page systems coexist: each PDF page contains parts of one or two original filing pages.
- A footnote marker sits inline in §4.6: "lifetime.(1)". The footnote text appears later, after §4.8, separated by a dashed line: "(1) In some cases, the laws of the jurisdiction in which the participant resides may require spousal consent to a change in beneficiary." (p.9).
- Signature lines and form fields are made of dashes and underscores.
- Straight ASCII quotes (`"`), whereas the other three documents use curly quotes.
- Drafting typo: Exhibit D says "Pursuant to Section 4.6 of the Section 4.1 of the Hubbell …" (p.23).

### 4.3 2015 Restatement (captured from HTML)

- **Sub-item lettering is wrong on the published page.** Rendering the pages confirmed that this is not an extraction artifact:
  - §1.1 definitions: "Administrator" is `(a)` and "Affiliate" is *also* `(a)`, so every later definition is labelled one letter lower than in 2005 (e.g. "Participant" is `(k)` in 2015 vs `(l)` in 2005; "Final Determination" is `(h)` vs `(i)`) (pp.3–5).
  - §2.1: an inline "(i) To hold all … in cash" is followed by another `(i)` for deposits, so the later items are shifted (p.7).
  - §3.1 starts at `(c)`; §5.1 items are `(c)`–`(e)`; §7.1 items are `(b)`–`(c)`; §8.6 items are `(c)`–`(d)`, where 2005 uses `(a)`, `(a)`–`(c)`, `(a)`–`(b)`, and `(a)`–`(b)` respectively.
  - The 2015 Exhibit C still cites "Sections 1.1(i) and 4.3" for Final Determination (p.30). That matches the *correct* (2005) lettering, not the letter printed in the 2015 definitions list.
  - **Consequence:** subsection letters in the 2015 text cannot be trusted for citations or metadata. Section numbers (e.g. 6.2, 4.10) are correct.
- List labels are sometimes on their own line, separated from the text they label ("(a)" then a new line with "“Affiliate” …").
- Word-break hyphen artifact: "non- affiliated" (§5.4, p.14).
- A stray closing quotation mark, copied from the amendment, ends §4.10(b): "…Section 409A of the Code.”" (p.12).
- Typos in the source:
  - §6.2 "the first to occurs of" (p.18)
  - "STATE OF NEW CONNECTICUT" in a notary block (p.25)
  - Exhibit A-2 "Article VII of the of the Amended and Restated Deferred Compensation Plan" (p.28)
- **Exhibit A names the wrong trust:** "Pursuant to Section 4.5 of the Hubbell Incorporated Grantor Trust For **Senior Management Plans** Trust Agreement" (p.26). Every other exhibit says "Non-Employee Director Plans".
- **Blank restatement date** in every exhibit form: "as amended and restated as of [______], 2015".

### 4.4 Amendments

- The First Amendment quotes the substituted §6.2 text and the new §4.10 inline. A chunker must not mistake that quoted text for the agreement's own §6.2 or §4.10 without amendment context.
- The First Amendment's split closing quotation mark (`”` on its own line, p.3) and a recital typo ("WHEREAS, the pursuant to Section 7.1", p.2).
- The Second Amendment states no explicit effective date.

---

## 5. Document Relationships and Timeline

```text
2005-01-01  ◄── retroactive effective date of the First Amendment
2005-03-14  Original Trust Agreement (as of; effective per §1.5)
2007-12-03  First Amendment signed by Company (effective as of 2005-01-01)
2008-02-01  First Amendment accepted by Trustee
2012-05-11  Second Amendment (adds §5.13; records Trustee's renaming to BNY Mellon)
2015-12-08  Amended and Restated Trust Agreement (as of; effective per §1.5)
2015-12-10/11  Restatement notarized (Company / Trustee signatories)
   ?        Anything after 2015: not in collection (❓)
```

- The First and Second Amendments amend the **2005 agreement** ✅.
- The Second Amendment explicitly acknowledges the First ✅.
- The 2015 restatement explicitly restates the **2005 agreement** "in its entirety" ✅. It names neither amendment (§7.1 below).
- ⚠️ **Date order differs from effective order.** The First Amendment was signed in 2007 but is effective as of January 1, 2005. A question like "what did §6.2 say in mid-2006?" therefore has two defensible answers:
  - the text in force *as later amended retroactively*: the amended definition
  - the text *as it was actually written at that time*: the original definition

  A version-aware system needs to distinguish effective dates from execution dates and must not order documents by filename year alone.

---

## 6. Amendment Analysis

### 6.1 First Amendment (signed December 3, 2007; effective as of January 1, 2005)

Effective-date clause (p.2) ✅:
> "NOW, THEREFORE, the Trust Agreement is hereby amended effective as of January 1, 2005, as follows:"

| # | Action | Target | Scope | Page | Exact instruction text |
|---|---|---|---|---|---|
| 1 | **Modify** (substitute) | §6.2 "Change of Control" definition | **Partial section**: paragraphs (1)–(4) are replaced; "the remainder of Section 6.2 remaining unchanged" | p.2 (substituted text continues to p.3) | "1. By substituting the following for the definition of “Change of Control” contained in Section 6.2 of the Trust Agreement through numbered paragraph (4), with the remainder of Section 6.2 remaining unchanged:" |
| 2 | **Add** | New §4.10 "Compliance with Section 409A" | **Entire new section**, with subsections (a) and (b) | p.3 | "2. By adding the following Section 4.10 to the Trust Agreement." |
| 3 | **Delete** | §6.3(c) | **Entire subsection**; §6.3(a) and (b) remain | p.3 | "3. By deleting Section 6.3(c) from the Trust Agreement." |

All three changes carry the single retroactive effective date of January 1, 2005 ✅.

**Change 1: §6.2 before and after** ✅

| Element | 2005 original (pp.13–14; filing pp.18–19) | As substituted by the First Amendment (pp.2–3) |
|---|---|---|
| Lead-in | "“Change of Control” shall mean any one of the following:" | "“Change of Control” means the first to occur of any one of the following:" |
| (1) Board | "Continuing Directors no longer constitute at least 2/3 of the Directors" | "Continuing Directors during any 12 month period no longer constitute a majority of the Directors" |
| (2) Voting power | Any person or group (Rule 13d-5) "becomes the beneficial owner … of 20% or more of the voting power" | Any person or group (Treas. Reg. §1.409A-3(i)(5)(vi)(D)) "acquires (or has acquired within the 12 month period …) … thirty percent (30%) or more of the voting power" |
| (3) | "the consummation of a merger or consolidation …, the sale of substantially all of the assets … or the liquidation or dissolution of the Company, unless … the incumbent Directors … will constitute at least 2/3 of the Directors of the surviving corporation …" | Any person or group "acquires ownership … of more than fifty percent (50%) of either (i) the voting power … or (ii) the fair market value of the Company" |
| (4) | "at least 2/3 of the incumbent Directors … determine that such proposed action, if taken, would constitute a change of control … and such action is taken" | "A sale of substantially all of the Company’s assets." |
| New proviso | – | "Provided, that the transaction or event described in subsections (1), (2), (3) or (4) constitutes a “change in control event,” as defined in Treas. Reg. §1.409A-3(i)(5)." |
| Exemptions | Holdings by the 1957 Louie E. Roche trust, the 1957 Harvey Hubbell trust, and ERISA plans "maintained by the Company or any affiliate" (applies to (2)) | The same three exemptions, applied to *acquisitions* under both (2) and (3); plans "maintained by an Employer or any affiliate of the Company" |
| Unchanged remainder | "Continuing Director" (board member on December 9, 1986 or designated by 2/3 of Continuing Directors); "Director"; the requirement that no Change of Control is deemed to occur until the Trustee receives written notice from the chairman, president, CEO, general counsel, CFO, or treasurer | Unchanged (the instruction says so explicitly; the 2015 text confirms it) |

Observation ✅: the substituted text uses the term "Employer", which is not defined in §1.1 of either the 2005 or the 2015 agreement.

**Change 2: §4.10 added** ✅ (p.3):
> "4.10. Compliance with Section 409A. (a) In no event shall the Trustee have any duty or responsibility in respect of compliance with Section 409A of the Code, either in respect of the Plan, the Trust, or in any other respect. Without limiting the generality of the foregoing, the Trustee may conclusively presume that each instruction or direction it receives from the Company, the Administrator, or the Recordkeeper is in compliance with Section 409A of the Code, and that each Payment Schedule and Termination Affidavit is in compliance with Section 409A of the Code. (b) Without limiting the generality of Section 4.10(a), the Company represents and warrants that no contribution shall be made to the Trust, and no direction shall be given to the Trustee to set aside or reserve assets in the Trust Fund, during any “restricted period” of a single-employer defined benefit plan … In addition, the Company represents and warrants that the assets held in the Trust shall not be utilized for the provision of benefits under any “nonqualified deferred compensation plan” in connection with any “restricted period” …"

The 2005 original has no §4.10; Article 4 ends at §4.9 ✅.

**Change 3: §6.3(c) deleted.** The deleted text, from the 2005 original (p.14; filing pp.20–21) ✅:
> "(c) In the event that at any time any amount is paid from the Trust Fund to creditors of the Company, the Company shall upon demand by the Trustee deposit into the Trust Fund a sum equal to the amount paid by the Trust Fund to such creditors. The Trustee shall be under no obligation to collect any such deposit."

§6.3(a) (stopping benefit payments when the Company is insolvent) and §6.3(b) (catch-up payment with interest when payments resume) are not affected ✅.

### 6.2 Second Amendment (May 11, 2012; no explicit effective date)

| # | Action | Target | Scope | Page | Exact text |
|---|---|---|---|---|---|
| 2 | **Add** | New §5.13 "Successors and Assigns" in Article 5 | **Entire new section** | p.1 | "2. Article 5 of the Agreement is hereby amended to add the following new language as Section 5.13:" |

The new §5.13 text ✅ (p.1):
> "5.13 Successors and Assigns. Neither party to this Agreement may assign this Agreement without the prior written consent of the other party, except that (i) the Trustee may assign this Agreement to any Affiliate of the Trustee, and (ii) any entity, that shall by merger, consolidation, purchase, or otherwise, succeed to substantially all the trust business of the Trustee shall, upon such succession and without any appointment or other action by the Company, be and become successor trustee hereunder. The Trustee agrees to provide notice of such successor trustee to the Company. Any assignment in violation of this provision shall be voidable at the option of the non-assigning party. This Agreement shall be binding upon, and inure to the benefit of, the Company and the Trustee and their respective successors and permitted assigns."

- **Modified:** none. **Deleted:** none ✅.
- The other paragraphs ✅:
  - ¶1: capitalized terms keep their Agreement meanings.
  - ¶3: the parties warrant their authority to sign.
  - ¶4: "As amended hereby, the Agreement remains in full force and effect …"
- The Trustee's renaming to BNY Mellon is recorded in a recital. The agreement text itself is not changed: for example, §8.3(b) still addresses "The Bank of New York" ✅.
- **Retroactivity:** none stated ✅.
- ⚠️ **Overlap:** §5.13 covers ground similar to the existing §5.12 (Merger or Consolidation of the Trustee) and §8.1 (Successors), neither of which was amended. All three appear in 2015 ✅. How they interact is a legal question, outside the scope of this analysis.

---

## 7. Restatement Analysis (2015)

### 7.1 Does it explicitly replace the prior agreement and amendments?

- ✅ It explicitly replaces the **2005 agreement**: "This Trust Agreement amends and restates in its entirety the Hubbell Incorporated Grantor Trust for Non-Employee Director Plans Trust Agreement … dated as of March 14, 2005." (p.2)
- ✅ It does **not** mention the First Amendment or the Second Amendment by name, and contains no clause saying the amendments are superseded.
- ✅ It does incorporate their content:
  - §4.10, word for word apart from punctuation (p.12)
  - §5.13, word for word (p.17)
  - the substituted §6.2 definition, word for word apart from the typo "first to occurs" and punctuation (p.18)
  - §6.3 with no subsection (c) (p.19)
- ⚠️ **Interpretation:** because it restates the amended 2005 agreement "in its entirety" and consolidates both amendments, it is reasonable to treat 2015 as the consolidated version from December 8, 2015 onward. That conclusion rests on reading the restatement clause plus the incorporated content; there is no explicit supersession language for the amendments.

### 7.2 Changes in 2015 that no amendment in the collection explains

The word-level diff of the 2005 and 2015 bodies (excluding sub-letter relabelling) found these substantive differences beyond the two amendments ✅:

| Provision | 2005 (page) | 2015 (page) |
|---|---|---|
| §1.1 "Participant" | "a non-employee member of the Board of Directors" (p.3) | "a **current or former** non-employee member of the Board of Directors" (p.4) |
| §4.5 Payment Schedules (timing) | "**Upon the execution of this Trust Agreement**, the Company shall deliver to the Trustee a list of current Participants …" (p.8) | "**Prior to a Change of Control**, the Company shall deliver to the Trustee a list of current Participants …" (p.11) |
| §4.6 spousal-consent footnote | Footnote (1): laws "may require spousal consent to a change in beneficiary" (p.9) | Footnote removed (p.11); Exhibit D adds a "Spouse’s Signature" line (p.31) |
| §8.3(a) Company notice address | "584 Derby Milford Road, P.O. Box 549, Orange, Connecticut 06477-4024" (p.16) | "40 Waterview Drive, Shelton, Connecticut 06484" (p.21) |
| Exhibits A-1 / A-2 / B-1 / B-2 | Lump-sum **or** monthly/installment payment options; affidavits cite "Section 4.1" (pp.19–22) | Lump sum only, tied to the Change of Control as defined in the Plans; affidavits cite "Section 4.2" (pp.27–30) |
| Exhibit A | "Non-Employee Director Plans" (p.18) | "Senior Management Plans" (drafting error, p.26) |

Unchanged ✅: Exhibit E (trustee fee schedule, e.g. market value fee "1/10 of 1% of assets with a minimum of $25,000") and all other section text.

❓ Whether these changes came from other amendments not in the collection, or were introduced by the restatement itself, cannot be determined.

### 7.3 Signatories and dates

✅ The restatement is dated "as of" December 8, 2015, but notarized on December 10 and 11, 2015. The exhibit forms leave the restatement date blank.

### 7.4 Trustee name inconsistency

- ✅ 2012: "THE BANK OF NEW YORK MELLON, formerly known as The Bank of New York".
- ✅ 2015: still "THE BANK OF NEW YORK, a New York banking corporation" (p.2) and "THE BANK OF NEW YORK, as TRUSTEE" (p.24).
- ⚠️ This conflict should be presented as-is (cite both), not resolved by the system.

---

## 8. Focus Provisions: Version Lineage

| Provision | 2005 Original (as executed) | First Amendment (eff. 2005-01-01) | Second Amendment (2012) | 2015 Restatement |
|---|---|---|---|---|
| **§4.10** Compliance with Section 409A | Does not exist (Article 4 ends at §4.9, p.9) | **Added** (p.3) | – | Present, same text (p.12; filing p.11) |
| **§5.13** Successors and Assigns | Does not exist (Article 5 ends at §5.12, p.13) | – | **Added** (p.1) | Present, same text (p.17; filing p.16) |
| **§6.2** Change of Control | Original definition: 2/3 Continuing Directors, 20% voting power, merger/consolidation, 2/3-incumbent-director determination (pp.13–14) | **Definition substituted** for paragraphs (1)–(4); remainder unchanged (pp.2–3) | – | Amended definition plus the unchanged remainder (pp.17–19; filing pp.16–18) |
| **§6.3(c)** Company redeposit of amounts paid to creditors | Exists (p.14) | **Deleted** (p.3) | – | Absent; §6.3 has (a) and (b) only (p.19) |

⚠️ Because the First Amendment is retroactive, a "point in time" view of §4.10, §6.2, and §6.3(c) for 2005–2007 depends on whether the question means the text as *written then* or as *effective after the retroactive amendment*.

---

## 9. Verified Facts, Assumptions, and Unknowns

**Verified (✅)**
- All four documents concern the same trust, between Hubbell Incorporated and The Bank of New York (later The Bank of New York Mellon).
- The dates, parties, amendment instructions, and section texts quoted above.
- The First Amendment is effective as of January 1, 2005 (stated in the First Amendment and repeated in the Second).
- The 2015 restatement states that it restates the 2005 agreement in its entirety, and does not name the amendments.
- The 2015 restatement contains §4.10, §5.13, the amended §6.2, and no §6.3(c).
- The 2015 restatement contains changes not traceable to either amendment (§7.2).
- All PDFs contain extractable text.

**Interpretations / assumptions (⚠️)**
- The Second Amendment took effect on May 11, 2012 (no effective date is stated).
- The 2015 restatement supersedes both amendments (inferred from the restatement clause and the incorporated content, not from explicit language).
- The 2015 filing was part of the FY2015 annual report (inferred from the file name).
- The 2015 sub-letter mislabelling is a drafting or conversion error, not a deliberate renumbering (inferred from Exhibit C still citing §1.1(i)).

**Unknown (❓)**
- Whether any amendment, restatement, trustee change, or termination occurred after December 8, 2015. **The 2015 restatement must not be presented as the current legally applicable agreement.**
- Whether other amendments existed between 2012 and 2015 (which would explain the changes in §7.2).
- Plan documents, Payment Schedules, Participants, the Recordkeeper's identity, trust asset values, and actual Change of Control or insolvency events. None of these are in the collection.

---

## 10. Evaluation Questions

Page numbers are PDF pages. "Version" says which document version the expected answer is grounded in.

| # | Category | Question | Expected answer | Source (section, page) |
|---|---|---|---|---|
| Q1 | Modified (latest version) | Under the 2015 restated trust agreement, what share of voting power must a person or group acquire to trigger a Change of Control under Section 6.2(2)? | Thirty percent (30%) or more of the voting power, acquired within a 12-month period ending on the date of the last acquisition, subject to the Roche trust, Hubbell trust, and employee benefit plan exemptions and the 409A "change in control event" proviso. | 2015 §6.2(2), p.18 |
| Q2 | Historical version | What voting-power threshold did Section 6.2(2) use in the original 2005 Trust Agreement as executed? | 20% or more of the voting power (becoming the beneficial owner, directly or indirectly). Replaced by 30% within a 12-month period by the First Amendment, effective as of January 1, 2005. | 2005 §6.2(2), p.13; First Amendment item 1, p.2 |
| Q3 | Modified (retroactive date) | When was the First Amendment signed, and as of what date is it effective? | Signed by Hubbell on December 3, 2007 and accepted by the Trustee on February 1, 2008; effective retroactively as of January 1, 2005. | First Amendment, pp.2–3 |
| Q4 | Added | Which document added Section 4.10, and what does it say about the Trustee's responsibility for Section 409A? | The First Amendment (item 2) added §4.10. The Trustee has no duty or responsibility for Section 409A compliance and may conclusively presume that instructions, Payment Schedules, and Termination Affidavits comply. §4.10(b) adds Company representations about "restricted periods". | First Amendment §4.10, p.3; 2015 §4.10, p.12 |
| Q5 | Added | What does Section 5.13 provide, and when was it added? | Added by the Second Amendment dated May 11, 2012. Neither party may assign without the other's prior written consent, except (i) the Trustee may assign to an Affiliate of the Trustee and (ii) a successor to substantially all of the Trustee's trust business becomes successor trustee automatically, with notice to the Company. A non-compliant assignment is voidable by the non-assigning party. | Second Amendment §5.13, p.1; 2015 §5.13, p.17 |
| Q6 | Added (version existence) | Does the original 2005 Trust Agreement contain a Section 5.13? | No. In the 2005 agreement Article 5 ends at §5.12 (Merger or Consolidation of the Trustee). §5.13 was added in 2012. | 2005 Art. 5, pp.9–13; Second Amendment p.1 |
| Q7 | Deleted | Must the Company redeposit into the trust amounts paid from the Trust Fund to its creditors? | Under the 2005 agreement as executed, yes (§6.3(c): on the Trustee's demand, though the Trustee need not collect). The First Amendment deleted §6.3(c), effective as of January 1, 2005, and the 2015 restatement has no §6.3(c). No such obligation appears in the amended or restated versions. | 2005 §6.3(c), p.14; First Amendment item 3, p.3; 2015 §6.3, p.19 |
| Q8 | Deleted (within a modified section) | Does the amended Change of Control definition still include a stockholder action that 2/3 of the incumbent Directors determine would be a change of control? | No. That was paragraph (4) of the original 2005 definition. The First Amendment replaced paragraph (4) with "A sale of substantially all of the Company’s assets", and all events must also be a 409A "change in control event". | 2005 §6.2(4), p.13; First Amendment p.3; 2015 §6.2(4), p.18 |
| Q9 | Unchanged | Within how many days must the Company or Administrator object to the Trustee's annual account before it is deemed approved? | Ninety (90) days after delivery. The account is filed within 60 days after the end of each Plan Year. Same in 2005 and 2015. | §5.8; 2005 p.11; 2015 p.15 |
| Q10 | Unchanged | How much notice is required to remove the Trustee, and what extra condition applies after a Change of Control? | Thirty (30) days' written notice. After a Change of Control, removal requires the written consent of two-thirds of the Participants to whom additional Benefits are payable under a Payment Schedule then in effect. | §5.10; 2005 p.12; 2015 p.16 |
| Q11 | Unchanged | When does the trust become irrevocable? | Upon a Change of Control (§7.2); before that, it is revocable by the Company. | §7.2; 2005 p.15; 2015 p.20 |
| Q12 | Changed by restatement (no amendment) | What address is given for communications to the Company, and has it changed? | 2005: 584 Derby Milford Road, P.O. Box 549, Orange, Connecticut 06477-4024. 2015: 40 Waterview Drive, Shelton, Connecticut 06484. Neither amendment in the collection changes it. | §8.3(a); 2005 p.16; 2015 p.21 |
| Q13 | Changed by restatement (no amendment) | Who counts as a "Participant" under the 2005 agreement versus the 2015 restatement? | 2005: a non-employee member of the Board participating in a Plan with a Payment Schedule in effect. 2015: a **current or former** non-employee member, with the same conditions. (In 2015 the definition is mislabelled "(k)".) | §1.1 Participant; 2005 p.3; 2015 p.4 |
| Q14 | Conflicting information | What is the name of the Trustee? | The 2005 agreement and First Amendment: The Bank of New York. The Second Amendment (2012) states it changed its name to The Bank of New York Mellon. The 2015 restatement still names "The Bank of New York". A good answer reports the conflict instead of picking one. | 2005 p.1; Second Amendment p.1; 2015 pp.2, 24 |
| Q15 | Not in collection | Who is the current Recordkeeper of the trust, and what are the trust's current assets? | Not available. §3.1 says the Company appoints and notifies the Trustee of the Recordkeeper, but no Recordkeeper is named, and no asset values appear. The system should say it cannot answer from the documents. | §3.1 (2005 p.6; 2015 p.8): no name given |
| Q16 | Not in collection (current applicability) | Is the 2015 restated agreement the trust agreement in force today? | Cannot be determined. The collection ends with the December 8, 2015 restatement; later amendments, restatements, or termination may exist. The system must not claim the 2015 version is currently in force. | – |

---

## 11. Recommended Chunking and Metadata Strategy (not implemented)

> **Historical note.** This section was written before implementation and is kept as background. The implemented system differs: chunks come from LangChain's `RecursiveCharacterTextSplitter`, and metadata is not hand-written. The manifest only lists the files; document type, dates, relationships and amendment actions are extracted by the local LLM and validated against the text (`docs/architecture.md`). The per-document facts in this analysis are used only to grade the evaluation (`evaluation/questions.json`), never by the application.

Recommended because the documents have a clean, consistent `N.N Title.` section structure, sections are small (median ~150 words), and the questions are mostly about specific sections and versions.

### 11.1 Pre-processing (per page, to keep page numbers)

1. Extract text page by page.
2. Remove noise:
   - browser header/footer lines (timestamp, URL fragments, `_`, `source=chatgpt.com`, `n/N`)
   - EDGAR header lines
   - SGML tags and `<PAGE>` markers
   - stand-alone printed page numbers
3. Rejoin hard-wrapped lines (needed for the 2005 document).
4. Normalize curly quotes to straight quotes (or the reverse, consistently), and fix the "non- affiliated" style hyphen splits.
5. Never write back to the original PDFs. Keep any cleaned text as derived data.

### 11.2 Chunking: one chunk per numbered section

- **Agreements (2005, 2015):**
  - One chunk per section (e.g. §4.10, §6.2), split on `^\d\.\d{1,2}\.?\s+Title.` headings.
  - Prefix each chunk with its article and section heading, e.g. "Article 6 – ENFORCEMENT; CHANGE OF CONTROL; CREDITORS > 6.2 Change of Control".
  - **Exception:** split §1.1 Definitions into one chunk per definition (~950 words in total; each definition is a natural retrieval unit, e.g. "Participant").
  - Keep §2.1, §6.2, and §6.3 whole (~400–600 words). Splitting them at subsections would separate provisos and the unchanged §6.2 remainder from the paragraphs they qualify.
  - ⚠️ Size estimate: ~600 words ≈ 800 tokens at ~1.3 tokens/word (not measured), well within the 4,096-token generation context, leaving room for 3–4 retrieved chunks plus the prompt.
- **Amendments:**
  - One chunk per amendment instruction ("1. By substituting …", "2. By adding …", "3. By deleting …").
  - One chunk for the recitals and effective-date clause.
  - The instruction chunk carries the quoted replacement text, so it is self-contained.
- **Exhibits:** one chunk per exhibit (A, A-1, …, E). They are low-value forms, but Exhibit E holds fee information.
- **Signature and notary pages:** at most one "execution" chunk per document (useful for "who signed / when" questions), with residential addresses removed. ⚠️ Excluding notary blocks entirely is also defensible.
- **Do not chunk by fixed token windows.** That would cut provisions mid-sentence and break section-level citations.
- **Do not use 2015 subsection letters as metadata.** Use section numbers only. Mention subsections in text, not in metadata.

### 11.3 Metadata

A small hand-written document manifest is simpler and more reliable than extracting dates automatically from four documents:

| Field | Example | Notes |
|---|---|---|
| `document_id` | `hubbell-2007-first-amendment` | Stable ID |
| `filename` | `02 – First Amendment (2007).pdf` | For citation |
| `document_title` | First Amendment to … | |
| `document_type` | `original` / `amendment` / `restatement` | |
| `execution_date` | `2007-12-03` | Company signature date |
| `effective_date` | `2005-01-01` | **Separate from execution date** |
| `effective_date_basis` | `stated` / `assumed_execution` | 2012 = `assumed_execution` |
| `amends_document_id` | `hubbell-2005-original` | Amendments and restatement |

Per chunk:

| Field | Example | Notes |
|---|---|---|
| `document_id` | | Joins to the manifest |
| `chunk_type` | `section` / `definition` / `amendment_instruction` / `recital` / `exhibit` / `execution` | |
| `article_number`, `article_title` | `6`, `ENFORCEMENT; CHANGE OF CONTROL; CREDITORS` | |
| `section_number`, `section_title` | `6.2`, `Change of Control` | Exhibits: `Exhibit A-1` |
| `definition_term` | `Participant` | Definitions only |
| `amendment_action` | `substitute` / `add` / `delete` | Amendment instructions only |
| `target_section` | `6.3(c)` | Amendment instructions only |
| `amendment_scope` | `partial_section` / `entire_section` / `entire_subsection` | Amendment instructions only |
| `page_start`, `page_end` | `13`, `14` | PDF pages |
| `chunk_index` | | Order within the document |

### 11.4 Version-aware hooks (for a later design discussion)

- The amendment-instruction chunks (`amendment_action` + `target_section` + `effective_date`) contain everything needed to build a per-section lineage like the table in §8. With only four documents, a hand-curated lineage table is also reasonable for evaluation.
- Date filtering must use `effective_date`, not `execution_date`, and must handle the First Amendment's retroactivity explicitly.
- The design must keep "latest document in the collection" separate from "currently in force". Answers should name the document version used, and state that later changes outside the collection may exist.

---

## 12. Open Questions for Review

1. For dates between 2005 and 2007, should the system answer with the text as originally written, or as retroactively amended? (§5, §8)
2. Should 2015 be treated as superseding both amendments, given that it only explicitly restates the 2005 agreement? (§7.1)
3. Should the 2015 changes that no amendment explains (§7.2) be presented as "changed by the restatement"?
4. Should notary and signature blocks be indexed, and should personal addresses be removed?
5. Should exhibits (blank forms) be indexed, or only Exhibit E?
