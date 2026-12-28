# Class Scan Review Workflow

## Goal

Connect one or more class scan PDFs to the current score workbook without requiring the user to split or rename every page.

## Intake

Accept a folder containing the current raw-score workbook and one or more class scan PDFs. The workbook may add `每人页数`, `扫描文件`, and `扫描页码` after the score and wrong-question columns.

Put one integer under `每人页数` when each student occupies a fixed number of consecutive pages. A value of `3` creates blocks `1–3`, `4–6`, and so on. A row-level `扫描页码` entry overrides the matching fixed block.

## Mapping order

Use this order.

1. explicit row-level `扫描页码`
2. the fixed block size from `每人页数`
3. the handwritten student name on the first page of each block
4. score and wrong-question IDs to cross-check an unclear name
5. a blank separator or cover page
6. manual review of the contact sheet

When a handwritten name is visible, it is the primary student key. Do not use roster order as a substitute. If the name remains unclear, record the range under `ambiguous` instead of guessing.

Create `scan_review/scan_index.json` with one record per student. Include the PDF path, start and end pages, evidence confidence, and evidence such as `handwritten_name_first_page` and `3_page_blocks`.

## Targeted reading

Read only the mapped pages needed for ownership, wrong questions, drawings, partial credit, or presentation evidence. Keep the original pages and a low-resolution contact sheet.

## Evidence table

Use these internal fields.

- student
- question_id
- observed_problem
- evidence_pages
- assistant_action
- assistant_action_evidence
- student_mastery
- status
- presentation_issue

Use `student_mastery_unknown` until a later check provides evidence. An original test scan proves what was written on that test. It does not prove later correction or mastery.

Set `presentation_issue` only when the scan clearly shows missing reasoning, formulas, units, or a conclusion. Handwriting that is merely unattractive does not qualify.
