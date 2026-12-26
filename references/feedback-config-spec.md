# Feedback Config Spec

## Purpose

Use this reference when a lesson PDF must be converted into a feedback configuration workbook that will later drive a parent-feedback generation script.

## Default Goal

Produce a filled `.xlsx` workbook that can be used directly. If the user provides an existing template, keep its structure unchanged and fill content into the existing layout.

## Sheet1 Rules

Typical fields:

- `lecture_no`
- `intro_full`
- `intro_high`
- `intro_medium`
- `intro_low`
- `threshold1`
- `threshold2`
- `full_score`
- optional `parent_focus_low`, `parent_focus_medium`, `parent_focus_high`, or `parent_focus`

Fill them with these rules:

- `lecture_no`: write only the lesson number.
- `intro_full`: use only for students who reach the full score; explicitly state that the student answered every question correctly or achieved the full score, then praise mastery and encourage maintaining the current habits. Do not replace the full-score fact with vague wording such as `整体完成度很高`.
- `intro_high`: praise solid mastery, clear thinking, and relatively complete analysis or calculation.
- `intro_medium`: affirm basic understanding and point out one concrete improvement direction.
- `intro_low`: stay gentle, avoid blunt negativity, and give actionable review advice.
- `threshold1` and `threshold2`: keep the existing values unless the user explicitly asks to change them.
- `full_score`: fill from the paper total score only if the field already exists or the user asks for it.
- `parent_focus_low` and `parent_focus_medium`: use for a repeated question type or a low-score pattern. Name the type of problem to focus on and state its core idea in one or two sentences. For example, explain an invariant or defining relation in plain language. This is a direction for targeted practice, not a request for the family to find a particular question.

Topic-source rules:

- determine the intro topic from the current `课前测` PDF itself
- do not use the current class summary, daily summary, or lecture title as the direct source of the intro topic
- even when the lecture title is broader, write the narrower tested topic that is actually assessed in the current paper

## Sheet2 Rules

Use one key per whole question or sub-question:

- whole question: `q1`, `q2`, `q3`
- sub-question: `q1_1`, `q1_2`, `q4_1`

Start every explanation in a consistent format such as:

- `✅ 第1题：`
- `✅ 第4题（2）：`

Each explanation should:

- be concise and natural
- explain the key idea, judgment basis, and conclusion
- avoid copying the PDF wording
- avoid stiff phrases like "正确答案是"
- prefer wording like "关键在于" and "先根据……再得到……"

Do not combine multiple sub-questions into one entry unless the workbook template explicitly does so.

For compact parent-status output, Sheet2 may add a third column named `家长摘要`. Keep `解析文本` as the internal explanation and write `家长摘要` in natural parent-facing language. A useful shape is `第2题里，孩子把……看成了……。做这类题时，先……`. Describe the mistaken reasoning and the method in ordinary sentences. Avoid labels such as `观察到的问题` and `核心抓手`. A fourth column named `助教处理事实` is internal-only. The generator does not expose it in parent output.

Parent-status summaries must not assign the child a correction, ask the family to find a practice question, promise a later exercise, or claim that the student has solved or mastered the problem. A `parent_focus_*` entry may recommend a broad question type for targeted practice and explain its core idea.

If the raw score sheet already uses sub-question wrong-number notation such as `2（2）` or `2（2、3）`, match that same granularity in the config workbook.

## Content Extraction Rules

Keep:

- tested knowledge point
- key solving condition
- main calculation or reasoning path
- final conclusion

Discard:

- long verbatim paragraphs
- unnecessary intermediate derivations
- page numbers, copyright lines, or system noise

## Style Rules

Write for parent communication:

- keep the tone warm and professional
- make intro paragraphs complete sentences, not fragments
- keep per-question explanations roughly balanced in length
- start all four intro paragraphs with `家长您好，`
- end `intro_full` and `intro_high` with `[拳头][太阳]`
- end `intro_medium` and `intro_low` with `[太阳][加油]`
- keep wording natural and avoid obvious model-style phrasing
- In intro advice, follow the user's preference: name the specific knowledge to consolidate or the distinctions to watch for, using wording such as `建议巩固……` or `注意区分……`.
- Avoid procedural advice such as `建议订正时……`, `订正时先……再……`, or generic instructions to draw, write equations, and fill in steps. Necessary reasoning steps still belong in the per-question explanations.

Avoid wording such as:

- `本次检测涉及`
- `从条件中提取关键信息`
- `梳理数量关系`
- `越来越稳`
- `更稳定`
- `更加稳定`

Prefer wording such as:

- `这次课前测主要考查`
- `抓住题目中的关键信息`
- `先把受力关系和变化过程想清楚，再列式计算`

## File Handling

- Save the completed workbook as a new file when possible.
- Prefer clear filenames based on the lesson or test name.
- Do not overwrite the source template unless the user explicitly asks for it.

## Final Check

Verify all of the following before finishing:

1. `lecture_no` matches the PDF.
2. all required intro fields are filled if the template expects them, including `intro_full` when present.
3. the intro topic comes from the current PDF, not from the class summary or lecture title.
4. question keys are continuous, correctly paired, and not shifted.
5. every explanation starts with the expected prefix format.
6. template parameters and structure were preserved.
7. no question or sub-question was missed.
8. when a template workbook was copied, `Sheet2` contains no leftover historical question rows.
9. all four intro paragraphs start with `家长您好，` and use the required tier-specific closing expressions.
10. no intro paragraph contains `更稳定`, `更加稳定`, or `越来越稳`.
