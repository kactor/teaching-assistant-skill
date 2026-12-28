---
name: shit
description: Process teaching-assistant workbooks, lesson PDFs, class scan PDFs, parent feedback, wrong-question books, and class summaries.
---

# Teaching Assistant Workflow

Keep these facts separate.

- `observed_problem` comes from scores, wrong-question records, or visible student work.
- `assistant_action` records what the assistant did internally.
- `student_mastery` remains unknown until a later check provides evidence.

## Workspace

```text
<workspace_root>/<subject>/
  materials/
    lecture_configs/
    daily_summaries/
    question_sources/
  classes/<class>/
    raw_scores/
    feedback_outputs/
    class_posts/
    wrong_question_summary/
    scan_inputs/
    scan_review/
```

## Branches

- `Init` creates missing term and class folders.
- `Daily Summary Workbook` creates a lesson-summary workbook from a PDF.
- `Feedback` creates direct PDF-to-parent feedback from scores and the current lesson PDF.
- `Scan Review` maps scan pages to students and records internal evidence.
- `Wrong-Question Summary` and `Wrong-Question Books` build cumulative wrong-question outputs.
- `Class Post Drafting` creates publishable class-summary text.

Read the matching reference before editing a branch.

- `references/feedback-config-spec.md`
- `references/feedback-from-pdf-workflow.md`
- `references/feedback-style-profiles.md`
- `references/scan-review-workflow.md`
- `references/daily-summary-workflow.md`
- `references/wrong-question-book-workflow.md`

## Parent feedback

Write a short message that sounds like a teacher talking to this family. The message should leave the parent pleased, calmer, or clear about what the child is working on.

### Single-request intake and privacy

The default workflow is self-contained in the current session. Do not launch a subagent or a new thread for ordinary feedback generation. Do not send student data, scan files, or internal prompts to another session. Do not expose agent logs or information from another class.

When the user says something like `生成 sunday 班第15讲`, resolve the inputs automatically.

1. Parse the class name and lecture number.
2. Search the active workspace for `classes/<class>/raw_scores/lectureN_raw_scores.xlsx`.
3. Use the matching `scan_inputs/lectureN` directory when it exists.
4. Use `materials/pdf/lectureN_analysis.pdf` when it exists, otherwise use the current test PDF found with the class inputs.
5. If more than one subject directory matches, use the current subject context. Ask only when the match remains genuinely ambiguous.

Read only the resolved class and lecture files. Do not rely on context from a previous conversation.

Every entry follows this shape.

1. Start with `家长您好，` and put the child's full name, score, and full score in the same first sentence. Use a form such as `家长您好，孩子这次16/20……` or `家长您好，孩子这次16分（满分20分）……`. Never omit the full score.
2. 完整姓名只写一次。Later references use `孩子`. Do not use a surname alone or `他/她`.
3. Use one evidence sentence with one to three accurate question numbers and an ordinary-language pattern. Preserve sub-question IDs. `7(2)` becomes `第7题第（2）问` or `第7题第二问`.
4. Include one short sentence with the key idea, the question-type approach, or a clear presentation habit. State a concept or relationship in ordinary language. Prefer a declarative sentence such as `这类题的关键是把电流方向和周围磁场方向对应起来` or `图像题的关键是看清坐标轴和变化趋势`. Do not write an instruction chain or a template phrase such as `先……再……`, `逐个……最后……`, `把……换成……`, `抓住一个核心`, `概念和图形接不上`, or `孩子需要……`.
5. End with `[太阳][加油]`.

Use about three sentences. The evidence sentence and the core-understanding sentence may be combined when the result remains natural.

For high scores, praise what the child handled well. For medium and low scores, explain the paper's supported difficulty or ability demand before locating the current question-type gap. A low score should describe a demanding type that is not familiar enough yet, not judge the child's overall ability. Keep one positive fact in view. Do not promise score recovery.

If scans have not been inspected, describe patterns as inferences from scores and wrong-question IDs. Never claim that a child漏掉、少看、没看、看错、混淆、 or 忘了 a condition. A scan of the original test does not prove later correction or mastery.

Keep the final message spoken and specific. Remove report language, empty praise, fear-first reassurance, meta-emotion instructions, formulas, calculation chains, and step-by-step solutions. Avoid telling the parent how to feel. Use ordinary subject words only when they help the parent understand the child's current question type.

Translate technical terms into parent language. Avoid named laws and specialist labels such as `等效电流`, `安培力`, `右手定则`, `叠加`, `合场`, `分场`, and `磁感应强度` when a plain description works. Say `导线中的电流方向`, `周围磁场的方向`, `几根导线一起作用`, or `磁场大小` instead. Keep a technical term only when removing it would make the core idea unclear.

The core-understanding sentence can be as short as `这类题先看清物体经历了什么变化，再判断能量怎么变` or `图像题先看坐标轴和变化趋势`. A presentation reminder is allowed only when the scan clearly shows missing reasoning, formulas, units, or a conclusion.

### Final check

- latest raw score and wrong-question IDs are preserved
- greeting and name rule are correct
- exactly one to three question numbers support the pattern
- sub-question numbers are accurate
- one core idea or habit is present
- no unsupported handwriting claim
- no formula, solution chain, technical report, or empty template phrase
- every entry ends with `[太阳][加油]`

## Feedback workflow

The default path is direct PDF-to-feedback. Read the current test or analysis PDF and the latest raw-score workbook. Use an internal UTF-8 JSON payload only when useful, then write the final workbook with `run_feedback_workflow.py`.

```json
{
  "students": {
    "学生姓名": "家长您好，……[太阳][加油]"
  }
}
```

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_feedback_workflow.py" \
  <raw_scores.xlsx> \
  --student-feedback <student_feedback.json> \
  --feedback-output <feedback_outputs/lectureN_parent_feedback.xlsx>
```

The direct PDF path does not create a lecture config workbook. The old config-driven path remains available for existing workbooks.

The direct writer validates the parent-facing rules before saving. If it reports a forbidden phrase, missing full score, wrong greeting, wrong ending, or an instruction chain, revise the draft and run it again. Do not bypass the validator by writing the workbook manually.

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_feedback_workflow.py" \
  <raw_scores.xlsx> \
  --lecture-config <lecture_config.xlsx> \
  --feedback-output <feedback_outputs/lectureN_parent_feedback.xlsx> \
  --parent-status
```

Do not assign correction work, ask the family to find a question, promise a later exercise, or claim correction or mastery.

## Scan review

Put one integer under `每人页数` in the raw workbook. A value of `3` creates three-page student blocks.

When a block's first page has a handwritten student name, use that name as the primary mapping key. Use the raw table's score and wrong-question IDs to cross-check unclear handwriting. Do not map by roster order when names are visible. Keep `scan_index.json` as the mapping record and mark any remaining ambiguity.

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_scan_review_workflow.py" <intake_root> \
  --score-workbook <raw_scores.xlsx> \
  --pages-per-student 3
```

Inspect contact sheets and read only mapped pages needed for ownership, partial credit, drawings, or presentation evidence. Use `student_mastery_unknown` unless a later check provides evidence.

Internal diagnosis fields are `student`, `question_id`, `observed_problem`, `evidence_pages`, `assistant_action`, `assistant_action_evidence`, `student_mastery`, `status`, and `presentation_issue`.

## Runtime

The repository does not include `.runtime`. Each agent creates it locally with `scripts/install_runtime.py`. Windows agents can use `scripts/install_runtime.ps1`. Linux agents can use `scripts/ensure_runtime.sh`.

```bash
PYTHON="$(python3 scripts/install_runtime.py)"
```

Keep generated dependencies inside `shit/.runtime`.

## Other branches

Use the existing bundled scripts for initialization, daily summaries, wrong-question books, and class posts.

1. generate the artifact
2. validate it
3. report the absolute output path

Do not claim an action was completed without an artifact or explicit evidence.
