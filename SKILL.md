---
name: shit
description: Process teaching-assistant workbooks, lesson PDFs, class scan PDFs, parent feedback, wrong-question books, and class summaries.
---

# Teaching Assistant Workflow

This skill turns one lesson's source files into usable teaching artifacts. Keep three facts separate throughout the workflow.

- `observed_problem` comes from scores, wrong-question records, or visible student work.
- `assistant_action` is an internal record of what the assistant actually did.
- `student_mastery` stays unknown until a later check provides evidence.

Parent feedback uses the observed problem, the visible error表现, and the key solving relation or method. For medium- and low-score students, add a lesson-level `parent_focus_low` or `parent_focus_medium` entry when a repeated question type needs targeted practice. State the core idea in plain language, such as a defining relation or an invariant, rather than naming a vague knowledge point. This is a practice direction, not a homework assignment. It does not ask the family to find a question, promise a later exercise, or claim that the student has solved or mastered the problem.

## Runtime

The repository does not include `.runtime`. Each agent creates it locally with `scripts/install_runtime.py`, and Git ignores the generated directory. Windows agents can use `scripts/install_runtime.ps1`. Linux agents may also use the `scripts/ensure_runtime.sh` wrapper.

Resolve the skill runtime once before using a bundled script.

Windows PowerShell:

```powershell
$PYTHON = & .\scripts\install_runtime.ps1
```

macOS, Linux, or WSL:

```bash
PYTHON="$(python3 scripts/install_runtime.py)"
```

Use `"$PYTHON"` for the bundled Python scripts. Keep generated dependencies inside `shit/.runtime`.

## Workspace layout

Use the active ASCII workspace root and keep shared material at class-type level.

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

Lecture configs are shared by class type and lecture. A class's raw score workbook remains the source for that class's scores and wrong-question IDs.

## Intake

Find only the files needed by the selected branch.

- Feedback needs the raw score workbook and the lecture config.
- A missing lecture config needs the current test or analysis PDF and a template.
- Scan review accepts one large class PDF or several PDFs. Pages for one student should be contiguous, but the user does not need to split or rename every page.
- The preferred raw-score layout adds `每人页数`, `扫描文件`, `扫描页码`, and optional `卷面备注` after the existing score columns. Put one integer under `每人页数`, such as `3`, to divide each scan PDF into three-page student blocks. Use row-level `扫描页码` only for exceptions.
- A class post needs the validated feedback, current raw scores, and the daily-summary workbook.

## Branch selection

- `Init` creates missing term and class folders.
- `Daily Summary Workbook` creates the reusable lesson-summary workbook from a PDF.
- `Feedback` creates parent feedback from scores and a lecture config.
- `Scan Review` indexes class scan PDFs, connects page ranges to the roster, and records internal diagnosis evidence.
- `Wrong-Question Summary` and `Wrong-Question Books` build cumulative wrong-question outputs.
- `Class Post Drafting` creates publishable class-summary text.

Read the matching reference before editing or generating that branch.

- `references/feedback-config-spec.md`
- `references/feedback-from-pdf-workflow.md`
- `references/scan-review-workflow.md`
- `references/feedback-style-profiles.md`
- `references/daily-summary-workflow.md`
- `references/wrong-question-book-workflow.md`

## Feedback

The lecture config is an internal question bank. `Sheet1` stores score-tier introductions and optional parent-facing focus directions such as `parent_focus_low` and `parent_focus_medium`. `Sheet2` stores the internal `解析文本`. It may also contain a short `家长摘要` column for compact parent output.

Use the fixed entry point.

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_feedback_workflow.py" \
  <raw_scores.xlsx> \
  --lecture-config <lecture_config.xlsx> \
  --feedback-output <feedback_outputs/lectureN_parent_feedback.xlsx> \
  --parent-status
```

`--parent-status` uses a compact fixed opening, then `家长摘要` when available. Each `家长摘要` should state what went wrong and the key relation or method that resolves it. If a lesson has a repeated weak question type, add `parent_focus_low` or `parent_focus_medium` to state the targeted practice direction and the core idea behind it. If a legacy config has no `家长摘要`, it compresses the internal explanation as a fallback. It never exposes the full internal explanation or legacy score-tier prose automatically.

If the lecture config is missing, derive the tested topics, question keys, and internal explanations from the current test PDF, write a structured JSON payload, and call the same workflow with `--payload`.

Existing external examples are style references only. Select `math_legacy` or `physics_legacy` only when the user asks to preserve that style. Use `compact` for new feedback.

## Scan Review

Run the indexing script on the intake folder.

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_scan_review_workflow.py" <intake_root> \
  --score-workbook <raw_scores.xlsx> \
  --source-test-pdf <blank_test.pdf>
```

The script first reads explicit `扫描页码` rows from the raw score workbook. If they are absent, it reads the single integer under `每人页数` and cuts each scan PDF into fixed blocks. A row-level `扫描页码` entry overrides that student's matching block while the remaining pages stay indexed. If that is absent, it uses the blank test PDF page count when available, renders contact-sheet PDFs, infers fixed page blocks, and writes `scan_review/scan_index.json`.

Inspect the contact sheets for ambiguous page ranges. Then read only the contiguous pages needed for each student's wrong questions, free-response work, drawings, or partial credit.

The internal diagnosis table uses these fields.

- student
- question_id
- observed_problem
- evidence_pages
- assistant_action
- assistant_action_evidence
- student_mastery
- status
- presentation_issue

Use `student_mastery_unknown` unless a later check provides evidence. A scan of the original test shows what was written on that test. It does not show that the student later corrected or mastered the method.

Set `presentation_issue` only when a large-question response omits necessary reasoning steps, formulas, units, or a conclusion. Handwriting that is merely unattractive but still complete and readable does not qualify. A parent reminder may mention the habit of writing the formula, substitution, and conclusion when the missing-step evidence is clear.

## Other branches

Use the existing bundled scripts for initialization, daily summaries, wrong-question books, and class posts. Keep the established artifact order.

1. generate feedback
2. validate the feedback workbook
3. generate the class post from current scores
4. report absolute output paths

Return the actual files created. Do not claim that a student action or a class post was completed without a generated artifact or explicit evidence.
