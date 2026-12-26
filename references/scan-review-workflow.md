# Class Scan Review Workflow

## Goal

Connect one or more class scan PDFs to the current score workbook without requiring the user to split or rename every student's page.

## Intake

Accept a folder containing:

- the current raw score workbook
- one or more class scan PDFs
- the current test PDF and optional analysis PDF
- an optional roster file when the score workbook has no student-name column

The preferred raw-score fields are `每人页数`, `扫描文件`, and `扫描页码`, placed after the score and wrong-question columns. Put one integer under `每人页数`, such as `3`, when every student occupies three consecutive pages in each scan PDF. The script then cuts each PDF into `1-3`, `4-6`, and so on. Use row-level `扫描页码` such as `1-3` only when a student has an exceptional range. A row-level map overrides the matching fixed block. Other pages remain covered by the global fixed-step blocks, and exceptional ranges are marked as explicit overrides.

Treat the class PDF as the primary scan container. Preserve each source PDF and page number. A student may occupy four pages or a variable contiguous range.

## Automatic page indexing

Use this order of evidence:

1. row-level `扫描页码` entries in the raw workbook
2. the single integer under raw-workbook `每人页数`
3. page count of the blank test PDF, when available
4. fixed page count when the total page count divides the roster into a plausible range
3. a visible student name on the first page of a block
4. a blank separator or cover page
5. the score-workbook roster order
6. model inspection of a contact sheet for unresolved boundaries

Create `scan_review/scan_index.json` with one record per student:

```json
{
  "student": "学生姓名",
  "pdf": "scan_01.pdf",
  "start_page": 1,
  "end_page": 4,
  "evidence_confidence": "high",
  "evidence": ["roster_order", "four_page_blocks"]
}
```

Never guess a name from an unclear handwritten page. Use `ambiguous` and keep the page range available for review.

## Targeted reading

Read only the contiguous page range needed for the student's wrong questions, free-response work, drawings, partial credit, or teacher-requested review. Keep a low-resolution contact sheet for triage and the original pages for handwriting detail.

## Evidence table

The internal diagnosis table should contain:

- student
- question_id
- observed_problem
- evidence_pages
- assistant_action
- assistant_action_evidence
- student_mastery
- status
- presentation_issue

Use `student_mastery_unknown` until a later explicit check exists. An original test scan proves what was written on that test. It does not prove that the student later corrected or mastered the method.

Set `presentation_issue` to `missing_steps` only when a large-question answer lacks necessary formulas, substitutions, units, or a conclusion. Do not flag handwriting style by itself. When the evidence is clear, the parent summary may add a short habit reminder about writing the formula, substitution, and conclusion.

## Parent output

Use the compact profile by default. Parent output contains the observed problem only. Assistant actions belong in the internal diagnosis record. Parent output must not add a child correction task, a home practice task, a question source, or a mastery claim automatically.
