# Feedback Source Workbook

## Purpose

Use this reference when the feedback script should read directly from the original teaching workbook.

## Supported Input Type

The workflow should accept the original workbook with title rows, merged cells, and a later header row.

## Original Workbook Pattern

In the validated example, the original workbook had:

- a title row at the top
- a second row grouping sections
- a third row containing `总分` and `错误题号`
- the name column labeled `姓名` on the row above the score header

That means the extraction logic must not assume row 1 is the final header row.

## Extraction Rules

When reading an original workbook:

1. scan rows until a row containing `总分` and `错误题号` is found
2. look for `姓名` or `学生姓名` on that row or the row immediately above it
3. use those three columns to build a normalized table with:
   - `学生姓名`
   - `总分`
   - `错误题号`
4. skip empty rows and rows without a valid student name
5. when there are multiple `错误题号` columns, prefer the one immediately after the `总分` column so the script uses the lesson-test column rather than later homework columns
6. skip rows whose score cell is blank; do not silently turn blank score rows into `0`
7. if a row has a student name but the score cell is blank, skip that row entirely instead of treating it as a valid zero-score record

Also detect `满分` from the source workbook when possible:

1. first look for text like `满分20分` in the title or grouped header rows
2. if that is missing, sum visible per-question point labels such as `第1题（3分）`
3. then compute score thresholds automatically:
   - low threshold = `floor(full_score * 0.5)`
   - high threshold = `floor(full_score * 0.8)`

The score sentence in the final parent feedback is script-owned:

- insert `孩子本次得分为：x/y。`
- place it after the first sentence of the intro paragraph
- do not ask the model to include score text inside the intro itself

## Wrong-Question Parsing

Wrong-question strings may mix whole-question ids and sub-question ids in the same workbook.

The parser should therefore support cases such as:

- `3`
- `3（2）`
- `3（2、3）`
- mixed separators such as `、`, `，`, `;`, or `；`

Required behavior:

1. a whole-question id like `3` should expand to all matching sub-questions if the config bank is keyed by sub-question rows
2. a partial expression like `3（2、3）` should expand only to `3(2)` and `3(3)`
3. do not misread a whole-question id as if it were already a sub-question expression
4. normalize full-width punctuation before parsing
5. preserve question-number meaning; do not invent missing sub-questions that were not requested by the source string

## Compatibility Rule

Do not reintroduce temp-workbook compatibility logic. The feedback branch should treat the teaching workbook as the only supported source format.

## Output Rule

The generated feedback workbook should still contain the normalized output columns:

- `学生姓名`
- `总分`
- `错误题号`
- `反馈`

## Chinese Path Handling

Chinese workbook paths are not the root problem by themselves. The unstable part is usually the temporary execution chain when long Chinese paths are embedded directly into terminal stdin snippets.

Use this stable order:

1. resolve files with Linux-native tools such as `find` or `rg --files`
2. capture the real full path first and quote every shell expansion
3. pass that full path into Python as an argument, environment variable, or already-resolved `Path`
4. avoid long heredoc-based `python -` calls that paste raw Chinese paths into the inline script body

This keeps path discovery separate from Python code and avoids shell-encoding mistakes.

## Fast Path

If the lecture config workbook already exists:

1. skip PDF inspection
2. skip workbook regeneration
3. skip fallback prompt logic
4. do not open or semantically inspect the existing config or raw workbook before execution
5. run `scripts/run_feedback_workflow.py` directly with the raw workbook, existing config, and output paths
6. accept a zero exit status plus a created, non-empty output workbook as sufficient validation
7. do not reconstruct feedback, compare question keys, export PDF/images, or perform row-by-row validation unless the script fails or the user explicitly requests inspection
8. if the script fails, return the exact error instead of falling back to PDF analysis or config regeneration

For this path, the target latency should be close to "find files and run the script", not "reanalyze the whole lesson".
