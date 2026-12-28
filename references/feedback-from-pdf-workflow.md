# Direct PDF Feedback Workflow

## Purpose

Generate personalized parent feedback directly from the current lesson PDF and the latest class raw-score workbook. The default deliverable is the final feedback workbook.

## Inputs

- current test or analysis PDF
- raw-score workbook with `姓名`, `总分`, and `错误题号`
- optional scan PDFs for page ownership, handwriting, drawings, partial credit, or presentation evidence

A lecture config workbook is a legacy compatibility input. The default path does not create one.

## Order

1. Read the current test or analysis PDF and identify the tested ideas and question types.
2. Read the latest raw-score workbook and preserve names, scores, and wrong-question IDs.
3. Map scan pages by handwritten first-page name when names are visible. Use score and wrong-question data to cross-check unclear names. Do not assume roster order.
4. Draft one parent message per student using the current parent profile.
5. Validate every entry and write the final workbook.

## Writing

Every entry starts with `家长您好，` followed by the full name, score, and full score. The full name appears once. Later references use `孩子`. Use about three sentences, one to three question numbers, one ordinary-language pattern, and one concise core idea or habit. End with `[太阳][加油]`.

The core sentence should state a relationship in ordinary language. Prefer `这类题的关键是……`. Reject `抓住一个核心`, `概念和图形接不上`, `孩子需要……`, and step sequences beginning with `先` or `逐个`.

For medium and low scores, explain the paper's supported difficulty or ability demand before locating the child's current question-type gap. Keep a positive fact in view. For high scores, describe what demanding work the child handled well.

Without inspected scan evidence, use inference language such as `涉及`, `落在`, or `容易出现`. Never state that the child漏掉、少看、没看、看错、混淆、 or 忘了 a condition. A scan shows the original test only. It does not prove later correction or mastery.

Translate specialist terms before writing. Do not stack named laws or technical labels in a parent sentence. The core-understanding sentence states one plain concept or relationship and does not become a sequence of instructions.

## Legacy config path

Use `write_feedback_config.py`, `generate_feedback_from_source.py`, and `--lecture-config` only when maintaining an older config-driven workbook. Do not create a config workbook as a side effect of the direct PDF path.

The direct writer validates greeting, full-score display, name usage, ending markers, question count, and forbidden parent-facing phrases before saving. Fix validation failures instead of bypassing the writer.
