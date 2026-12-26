# Feedback From PDF Workflow

## Purpose

Use this reference only when a lecture config workbook is missing and the workflow must create one from a lesson-analysis PDF.

In this skill family, `反馈` means `家长反馈`.

## Required Inputs

Required:

- the lesson-analysis PDF
- either an existing lecture workbook, a reusable workspace template workbook, or the bundled `assets/feedback_template.xlsx` fallback

Default granularity:

- create one feedback configuration workbook per class type per lecture
- do not duplicate the same lecture workbook for multiple classes under the same class type unless the user says the content should differ
- save generated lecture workbooks under `资料\课前测配置`
- keep reusable templates under `资料\反馈配置模板`
- never store lecture config workbooks under class folders

## Hard Rule About Templates

`资料\反馈配置模板` is a template-only folder.

Files there may already contain sample content, historical content, or partially filled content. That does not make them the authoritative lecture workbook for the current lecture.

Use this rule:

1. first look in `资料\课前测配置` for the current lecture workbook
2. if it exists, use it directly and skip this PDF workflow
3. only if it does not exist, copy a reusable file from `资料\反馈配置模板`
4. if the active workspace has no reusable template, copy the skill's clean `assets/feedback_template.xlsx` fallback
5. save the copied result into `资料\课前测配置` as the lecture workbook
6. only then analyze the PDF and fill or update the lecture workbook

Do not run parent-feedback generation directly from a file that still lives in `资料\反馈配置模板`.
Do not inspect a template file just to decide whether it happens to already match the current lecture. If the lecture config exists, skip the template folder entirely.

## Workbook Lookup Order

For a given class type and lecture:

1. first look in `资料\课前测配置` for an existing lecture workbook
2. if an existing lecture workbook is found, use it directly and skip PDF analysis by default
3. only if step 1 does not find a lecture workbook, look in `资料\反馈配置模板` for the reusable template
4. if the workspace template is also missing, use the bundled `assets/feedback_template.xlsx`
5. create the lecture workbook from the selected template only when step 1 does not already exist
6. only after the lecture workbook is missing and created from template should the model read the PDF and generate workbook content
7. after the lecture workbook is ready, use it to generate the final parent-feedback Excel workbook in the class folder `反馈结果`

## Core Analysis Framework

Do not treat the task as remembering a fixed subject-specific wording set. First analyze the paper itself, then write the workbook from that analysis.

For every new PDF, extract these three layers before drafting:

1. `主题主线`
2. `能力维度`
3. `题目结构`

Then map those layers into the workbook:

- `主题主线` drives the opening sentence of `intro_full`, `intro_high`, `intro_medium`, and `intro_low`
- `能力维度` drives the middle sentence about what the student did well or still needs to improve
- `题目结构` drives `Sheet2` key naming and whether questions should be split

## Topic Source Priority

When creating or revising a parent-feedback config for a `课前测`, determine the topic line from the current test paper itself.

Use this priority:

1. first read the current lesson-analysis PDF and summarize the actually tested knowledge points from the real questions
2. use the PDF question content as the only authoritative source for the feedback topic line
3. do not use the class-summary title, daily-summary title, or lecture title as the direct source of the feedback topic

Reason:
`课前测` is a pre-class test. It checks previously learned content rather than the content taught in the current class. Therefore, the feedback topic must come from the test paper itself, not from the current class summary.

## Class Summary Is Not A Feedback Topic Source

The class-summary workflow and the parent-feedback workflow have different source boundaries.

Use this rule:

1. `课堂总结` may be used only for the class-post branch
2. `课堂总结` must not be used to decide the topic line, ability line, or question explanations of a parent-feedback config
3. even if the class-summary title looks related, do not copy or adapt it into feedback wording
4. do not infer the feedback topic from `今日学习第X讲——...`

The parent-feedback topic must be derived from the actual tested questions in the PDF.

## Do Not Reuse Lecture Title Directly

Do not directly reuse a broad lecture label as the feedback topic if the paper tests a narrower subset.

Example:
if the current lecture is labeled `力电综合`, but the current `课前测` only tests `浮力、压强、密度` related content, then the feedback intro must be written around `浮力、压强与密度综合应用`, not `力电综合`.

This rule still applies even if the broader lecture title also appears in the daily summary or class summary workbook.

## Lecture And Score Identification

Determine `lecture_no` by extracting only the number from `第X讲` in the PDF title or heading.

Determine `full_score` with this priority:

1. explicit total score in the PDF
2. stable sum of visible question points
3. existing non-empty workbook value

If `full_score` still cannot be determined reliably, leave the existing value untouched or mark it for user confirmation.

## Question Structure

Build the structure by final callable question units rather than broad section names.

- whole question: `q1`, `q2`
- sub-question: `q1_1`, `q1_2`, `q4_2`

Split into sub-questions only when the PDF structure or explanation structure supports stable separate calls.
If the split is ambiguous, prefer under-splitting over wrong splitting.

## Sheet1 Rules

- `lecture_no` may be copied or updated from the detected lecture number
- `intro_full`, `intro_high`, `intro_medium`, and `intro_low` are model-generated from the actual tested topic and abilities in the current PDF, not from the class summary or lecture title
- keep existing non-empty content when the user wants blank-only filling
- keep workbook structure stable

## Sheet2 Rules

Write one explanation per final key.

- `第1题` -> `q1`
- `第4题（1）` -> `q4_1`
- `第4题（2）` -> `q4_2`

Start each text in a consistent format:

- `✅ 第1题：`
- `✅ 第4题（2）：`

Compress each explanation into:

1. key judgment
2. main relation, method, or reasoning path
3. final conclusion

These explanation texts are model-generated summaries. They should not be large verbatim copies of the PDF explanation section.

When the raw score sheet already uses sub-question notation such as `2（2）` or `2（2、3）`, `Sheet2` must use the same sub-question granularity.
Do not collapse those rows back into a whole-question key such as `2`.

## Structured Model Output

Before anything is written into Excel, the model should first produce a structured JSON payload rather than free-form prose.

Preferred shape:

```json
{
  "lecture_no": 4,
  "intro_full": "...",
  "intro_high": "...",
  "intro_medium": "...",
  "intro_low": "...",
  "sheet2": {
    "q1": "...",
    "q2": "...",
    "q3": "..."
  }
}
```

Rules:

- `lecture_no` is a single value
- the four intro fields are full parent-facing paragraphs; `intro_full` is used only when the student reaches full score
- `sheet2` is a mapping from final question key to explanation text
- question keys must match the workbook's actual key scheme
- the model should not output unrelated explanation outside this structure
- when a template workbook is copied to create a new lecture config, the payload key set must exactly match the final non-empty key set written into `Sheet2`

For the fixed workbook-writing entry point, the model should output UTF-8 JSON directly and pass it to `scripts/write_feedback_config.py`.

Minimal JSON example:

```json
{
  "lecture_no": 4,
  "intro_full": "...",
  "intro_high": "...",
  "intro_medium": "...",
  "intro_low": "...",
  "sheet2": {
    "q1": "...",
    "q2": "..."
  }
}
```

## Style Rules

Write for parent communication:

- warm and professional
- natural rather than mechanical
- concise rather than proof-like
- consistent in tone across all rows
- start all four intro paragraphs with `家长您好，`
- end `intro_full` and `intro_high` with `[拳头][太阳]`
- end `intro_medium` and `intro_low` with `[太阳][加油]`

Prefer phrases like:

- `重点考查`
- `对……的理解较清晰`
- `能够较好地……`
- `还可以进一步提升`
- `建议后续加强……`

Avoid phrases like:

- `正确答案是……`
- `正确选项是……`
- `这题很简单……`
- `孩子没有掌握……`
- `明显错误……`
- `本次检测涉及……`
- `从条件中提取关键信息`
- `梳理数量关系`
- `越来越稳`
- `更稳定`
- `更加稳定`

Prefer concrete and natural parent-facing wording such as:

- `这次课前测主要考查……`
- `抓住题目中的关键信息`
- `先把受力关系和变化过程想清楚，再列式计算`

## Delivery Standard

Deliver a completed `.xlsx` workbook, not just plain text.
Save as a new file by default instead of overwriting the source template.

When the user asks to `生成反馈`, the default deliverable is:

1. a lecture config workbook in `资料\课前测配置`
2. a final parent-feedback Excel workbook in the class folder `反馈结果`

Do not substitute this with a `.txt` class-post draft unless the user explicitly asks for `总结` or a class post.
The current working directory must not change these destinations.

## Content Source Boundary

When creating a missing lecture config workbook from PDF:

- `lecture_no`: derived from the PDF heading or title
- `full_score`: derived from the PDF only if stable; otherwise keep the existing workbook value
- `intro_full`, `intro_high`, `intro_medium`, `intro_low`: generated by the model from the actual tested content in the current PDF only
- `Sheet2` explanation texts: generated by the model as compressed parent-facing explanations
- workbook structure, sheet names, existing keys, threshold fields, and other unchanged template parameters: copied from the template unless the user explicitly requests changes
- class summary text, daily summary text, and lecture titles are not valid topic sources for these intro fields

After the model produces this structured payload, a fixed Excel-writing entry point should write it into the copied lecture workbook.
The default write entry point is `scripts/write_feedback_config.py`.

Do not let the model directly "write the workbook" through ad-hoc terminal text.

Do not copy long PDF passages verbatim into the workbook.

When the lecture workbook is created from a template, clear template-era `Sheet2` question rows before finalizing and verify that the remaining non-empty keys belong only to the current lecture.

## Exceptions

Mark for user confirmation instead of guessing when:

- the PDF lecture number is missing
- total score is unclear
- workbook keys do not align with the detected question structure
- a sub-question split is ambiguous
- workbook field names do not have a stable meaning
- the PDF question body and explanation section disagree in a way that affects numbering or conclusions
