# Wrong-Question Book Workflow

## Inputs

- `wrong_question_summary/summary.xlsx`
- one cover PDF under `cover`
- `materials/question_sources/lecture_map.txt`
- a test-source PDF and optional homework-source PDF

The summary uses `学生姓名`, `第N讲测试`, and `第N讲作业`. Cells contain main question numbers; blank and `0` mean no wrong questions. Never infer questions from scores.

Scan all worksheets of all raw workbooks, including nonstandard substitute-teacher filenames. Use the worksheet heading to identify its lecture. When a lecture has duplicate copies, prefer the canonical `lectureN_raw_scores.xlsx`; record the chosen file and sheet in `input_sources.json` and stop on conflicting equally authoritative copies.

## Mapping

`lecture_map.txt` accepts CSV rows such as `7,8,0` or semantic rows such as `第7讲 测试=8 作业=0`. Zero means that source is absent.

Each question occupies one page:

- test page = `test_start_page + question_no - 1`
- homework page = `homework_start_page + question_no - 1`

Always rebuild `summary.xlsx` from every current raw workbook. Never merge the old summary. A requested range such as `1-5` filters generated PDF pages only.

## Lightweight Cover

The script must:

1. render every cover PDF page once at 200 DPI as JPEG quality 90
2. create matching PDF pages and fill each page with its rendered background
3. write the student's name on the first page with the built-in `china-s` font
4. avoid embedding or searching for external font files

Keep the name position, size, and color as script constants. Do not copy the original cover PDF into each book because its embedded fonts make every output unnecessarily large.

## Font Resources and File Size

After appending all question pages and before saving each completed book, call `target.subset_fonts()`, then save with `garbage=4, deflate=True`. Keep the existing `insert_pdf` resource reuse across pages from each source.

A full CJK font such as SimSun can occupy many megabytes even in a book with only a few pages. Rasterizing the cover and reusing page resources do not remove unused glyphs from fonts embedded in the question pages. Prefer font subsetting before changing question-image quality or rasterizing question pages.

When changing this optimization, compare the original and optimized PDFs for page count, extracted text, and rendered-page pixels. Check representative source fonts; a complete batch comparison is useful when feasible. Keep an original copy until validation passes. Report the resulting total bytes and largest PDF alongside generation totals.

Check the actual destination's per-file limit before upload; do not assume one WPS account's limit applies to every account. A generic upload “network error” can conceal an HTTP 403 `fileSizeLimit` response. Inspect the response before repeating an unchanged upload, and verify completed cloud files by filename, size, and checksum when available.

## Output

Append mapped question pages unchanged and add no footer. Skip students without wrong-question data and skip unavailable homework pages. Produce:

- `wrong_question_summary/wrong_question_books/<student>_错题集.pdf`
- `wrong_question_summary/wrong_question_books/report.txt`
- `wrong_question_summary/<class_name>_wrong_question_books.zip`

The report records `OK`, `SKIP`, and `FAIL` details plus totals.
