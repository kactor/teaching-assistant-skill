# `shit` Teaching-Assistant Workflow

This skill processes score workbooks, lesson PDFs, class scan PDFs, parent feedback, class summaries, and wrong-question books.

## Branches

- `Init` creates term and class directories.
- `Daily Summary Workbook` builds daily-summary workbooks.
- `Feedback` generates personalized parent feedback from the current PDF and scores.
- `Scan Review` indexes contiguous page blocks and records internal diagnosis.
- `Class Post Drafting` prepares class-summary text.
- `Wrong-Question Summary` and `Wrong-Question Books` aggregate wrong questions and produce PDF books.

## Default layout

```text
<workspace_root>/<subject>/
├── materials/
│   ├── lecture_configs/
│   ├── daily_summaries/
│   └── question_sources/
└── classes/<class>/
    ├── raw_scores/
    ├── feedback_outputs/
    ├── class_posts/
    ├── wrong_question_summary/
    ├── scan_inputs/
    └── scan_review/
```

The current lesson PDF and raw score workbook drive the default feedback path. Lecture configs remain available for legacy workbooks. Score workbooks and scan files belong to individual classes.

When a user names a class and lecture without paths, resolve the matching raw workbook, analysis or test PDF, and scan directory inside the active workspace. Ordinary feedback generation stays in the current session and does not send student data to another agent or thread.

## Input contract

The score workbook should expose `姓名`, `总分`, and the lesson-test `错误题号` column. Feedback configs use `Sheet1` with `key/value` and `Sheet2` with question IDs and explanations.

Scan review accepts one class PDF or several PDFs. The score workbook may add these fields after the score columns:

```text
每人页数 | 扫描文件 | 扫描页码 | 卷面备注
```

Enter one value under `每人页数`, such as `3`, to split each PDF into `1–3`, `4–6`, and subsequent blocks. Use row-level `扫描页码` for exceptional ranges.

When a block's first page has a handwritten name, map by that name and use the score and wrong-question columns to cross-check unclear handwriting. Do not use roster order when names are visible.

## Feedback boundary

Parent feedback states observed errors, concrete reasoning mistakes, question-type direction, and the central method. It does not claim correction or mastery and does not ask families to find or complete a prescribed exercise.

Internal scan diagnosis keeps `observed_problem`, `assistant_action`, `student_mastery`, and `presentation_issue`. Unattractive handwriting alone does not create a presentation warning.

## Reuse

Before reuse, check the workbook fields, feedback-config schema, and directory layout. Adapt input detection and paths when those structures differ.
