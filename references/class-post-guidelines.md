# Class Post Guidelines

## Purpose

Use this reference when preparing the formal lesson update that will be posted after the current class.

## Required Inputs

- the current lesson number
- the daily study summary workbook
- the raw score sheet for the same lesson

## Data To Extract

From the daily study summary workbook, extract:

- the learning content of the current lesson
- any concise summary of methods, knowledge points, or common difficulties

From the raw score sheet, extract:

- full-score student names
- class average score
- optional participation or completion highlights if already present in the source

## Drafting Structure

Organize the final post in this order:

1. lesson or test title
2. short class learning summary
3. score highlights for the current lesson
4. full-score student mention when available
5. short closing sentence suitable for parents

In the validated workbook style, the main summary body is already prepared in the daily study summary workbook. For this branch, prefer:

1. read the full summary text for the current lecture from the workbook
2. keep the title, `本节重点`, `学习关键`, and `课后作业` sections as written
3. replace the trailing `课前测情况` placeholder block with live statistics from the raw score workbook

Expected score block pattern:

```text
🌟课前测情况（满分17分）:
最高分：张三、李四同学17分[庆祝][庆祝]
平均分：11.31分
```

The highest-score line must keep the `[庆祝][庆祝]` suffix whenever that line is present.
Prefer generating the score block through `scripts/run_class_summary_workflow.py` instead of rebuilding it manually in free text.

## Tone

Keep the writing:

- polished and ready to publish
- warm but not overly casual
- concise enough for a parent group message
- faithful to the source data

## Cautions

- Do not mix data from different lesson numbers.
- Do not invent student achievements that are not present in the sheet.
- If no student achieved full score, omit that sentence instead of forcing it.
- If average score formatting is messy, normalize it before using it in the post.
- If the summary workbook already contains a `待统计` placeholder, replace only that trailing score section rather than rewriting the earlier learning-content sections.
- If the summary workbook contains emoji, read the workbook directly and keep the text in a UTF-8 file workflow. Do not paste the summary body through terminal inline text blocks.
