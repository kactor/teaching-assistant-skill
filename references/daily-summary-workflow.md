# Daily Summary Workbook Workflow

## Purpose

Use this workflow to turn a lecture, handout, or homework PDF into the reusable daily-summary `.xlsx` consumed by `run_class_summary_workflow.py`.

The output workbook has two columns:

- `讲次`
- `总结文字`

Each data row represents exactly one lecture. This workbook contains no live score statistics; the later class-post workflow replaces `待统计` with current class results.

## Source Selection

Use the exact PDF named by the user and distinguish the source type before writing:

- **Lecture or handout PDF:** read each lecture's own pages and summarize the taught content directly. Preserve its explicit lecture title. This is source-grounded summarization, not inferred lesson reconstruction.
- **Homework or `加油站` PDF:** the exercises and solutions show what the lesson is practicing rather than directly stating everything taught. Reasonably infer the current lecture's title, key points, and learning keys from recurring question types and solution methods within that lecture's page range.

If the user gives both types, use the lecture PDF as the primary source for the summary and use the homework PDF only to confirm emphasis or homework wording. Do not describe lecture-derived content as inferred merely because it has been condensed into a summary.

An existing daily-summary workbook is a layout template only. Do not reuse its titles or summary prose as evidence for a new course or term.

## Lecture Boundaries

Before drafting content, build a boundary map for all requested lectures using the strongest available source:

1. one PDF per lecture
2. PDF bookmarks or outline entries
3. explicit page headings such as `第7讲`
4. page ranges supplied by the user

Record the inclusive page range for every lecture. Stop for clarification when two lectures cannot be separated reliably.

After the boundary map is ready, process lectures sequentially:

1. read only the current lecture's page range
2. identify or infer its title
3. write that lecture's key points and learning keys
4. finish its payload entry
5. only then move to the next lecture's content

Do not read a complete multi-lecture PDF, form one global interpretation, and distribute similar prose across all rows. Adjacent lectures may share concepts, but each row must reflect its own pages.

## Title Rule

The first line of each summary is:

```text
🌟🌟今日学习第N讲——标题
```

The text after `——` is the lecture title. The JSON `title` field contains only that suffix, not the `今日学习` prefix.

Choose the title in this order:

1. If the source explicitly prints `今日学习...——标题`, copy the text after the dash exactly.
2. Otherwise preserve an explicit lecture title from the same lecture's title page, page header, or bookmark.
3. If a homework or `加油站` source has no explicit title, infer one concise noun phrase from the recurring topic and methods in that lecture only.

Mark the payload field `title_origin` as `source` or `inferred`. Do not expose that marker in the finished workbook. Never borrow a title from a previous daily-summary workbook.

## Content Rules

For each lecture:

- write 2-4 `key_points` describing the main concepts, relationships, or method families taught by that lecture
- write 2-3 `learning_keys` describing the decisions or common distinctions students must make when solving the lecture's problems
- summarize at lesson level instead of listing answers question by question
- keep statements grounded in the current lecture pages
- for a homework or `加油站` source, keep the inference bounded by the current lecture's repeated question types and solution methods; do not invent experiments, classroom activities, scores, or claims not supported by those pages
- use concise parent-facing Chinese and avoid copying long passages from the PDF
- set `homework` to the actual assigned wording when known; otherwise use `第N讲加油站`

The writer always appends:

```text
🌟课前测情况
待统计
```

Do not place score statistics in the payload.

## Structured Payload

Write a UTF-8 JSON file with this shape:

```json
{
  "sheet_name": "初三物理S+",
  "source_kind": "homework",
  "lectures": [
    {
      "lecture_no": 1,
      "source_pages": [1, 5],
      "title": "万有引力",
      "title_origin": "inferred",
      "key_points": [
        "开普勒定律描述行星运动的轨道、快慢和周期关系。",
        "万有引力大小与质量和距离有关。"
      ],
      "learning_keys": [
        "公式中的距离应使用两个物体的质心间距。",
        "先判断研究对象和适用模型，再选择对应关系。"
      ],
      "homework": "第1讲加油站"
    }
  ]
}
```

Requirements:

- `source_kind` is `lecture` or `homework`
- `lectures` is non-empty, ordered by lecture number, and uses a continuous lecture range
- `source_pages` is the inclusive page range used for that lecture
- `title_origin` is `source` or `inferred`
- `key_points` and `learning_keys` contain unnumbered sentences; the writer adds numbering
- lecture numbers, page ranges, and titles must be finalized before writing the workbook

## Workbook Writing

Use the fixed entry point:

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_daily_summary_workflow.py" \
  payload.json \
  --output materials/daily_summaries/phy3_daily_summary1-6.xlsx \
  --template path/to/existing_daily_summary.xlsx
```

Omit `--template` to use the built-in two-column layout. The writer copies only formatting from a template and replaces all template data rows. It refuses to replace an existing output unless `--overwrite` is explicitly supplied.

## Validation

After writing:

1. confirm the sheet has `讲次` and `总结文字` in `A1:B1`
2. confirm every requested lecture appears exactly once and no lecture is missing
3. confirm each summary contains exactly one title line and exactly one each of `本节重点`, `学习关键`, `课后作业`, and `课前测情况`
4. confirm the title after `——` matches the structured payload and any explicit source title
5. inspect several rows for lecture-specific content rather than repeated global wording
6. run `unzip -t` on the `.xlsx`
7. render with LibreOffice and inspect the result when available

Return the finished `.xlsx` path. Keep payload and rendered files transient unless the user requests them.
