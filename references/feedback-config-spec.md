> This file documents the optional legacy lecture-config path. The default workflow writes direct per-student feedback from the current PDF and raw score workbook.

# Legacy Feedback Config

Use this path only when an existing workbook or an older automation requires a lecture-config file.

## Workbook

Keep the user's workbook structure unchanged. Typical fields are:

- `lecture_no`
- `intro_full`
- `intro_high`
- `intro_medium`
- `intro_low`
- `threshold1`
- `threshold2`
- `full_score`
- optional `parent_focus_*`

Keep existing thresholds and non-empty values unless the user explicitly asks for a change. Derive tested topics from the current test or analysis PDF. Do not use a class-summary title as the topic source.

## Question keys

Use one key per whole question or sub-question.

- whole question `q1`, `q2`
- sub-question `q1_1`, `q1_2`, `q4_1`

Preserve the granularity used by the raw score sheet. Keep `解析文本` internal. An optional `家长摘要` must follow the current parent feedback standard from `SKILL.md`.

## Compatibility

The legacy path may preserve historical workbook prefixes or emoji when the user explicitly asks for that style. It must not change the default direct PDF feedback rules. Do not overwrite a source template unless the user explicitly asks for it.
