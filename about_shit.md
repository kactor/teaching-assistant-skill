# `shit` Teaching-Assistant Workflow

This skill processes score workbooks, lesson PDFs, class scan PDFs, parent feedback, class summaries, and wrong-question books.

## Branches

- `Init` creates term and class directories.
- `Daily Summary Workbook` builds daily-summary workbooks.
- `Feedback` generates parent feedback from scores and a lecture config.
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

Lecture configs are shared by class type. Score workbooks and scan files belong to individual classes.

## Input contract

The score workbook should expose `姓名`, `总分`, and the lesson-test `错误题号` column. Feedback configs use `Sheet1` with `key/value` and `Sheet2` with question IDs and explanations.

Scan review accepts one class PDF or several PDFs. The score workbook may add these fields after the score columns:

```text
每人页数 | 扫描文件 | 扫描页码 | 卷面备注
```

Enter one value under `每人页数`, such as `3`, to split each PDF into `1–3`, `4–6`, and subsequent blocks. Use row-level `扫描页码` for exceptional ranges.

## Feedback boundary

Parent feedback states observed errors, concrete reasoning mistakes, question-type direction, and the central method. It does not claim correction or mastery and does not ask families to find or complete a prescribed exercise.

Internal scan diagnosis keeps `observed_problem`, `assistant_action`, `student_mastery`, and `presentation_issue`. Unattractive handwriting alone does not create a presentation warning.

## Reuse

Before reuse, check the workbook fields, feedback-config schema, and directory layout. Adapt input detection and paths when those structures differ.
