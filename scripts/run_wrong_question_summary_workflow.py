from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import openpyxl


TXT_STUDENT_NAME = "\u5b66\u751f\u59d3\u540d"
TXT_NAME = "\u59d3\u540d"
TXT_SCORE = "\u603b\u5206"
TXT_WRONG_QIDS = "\u9519\u8bef\u9898\u53f7"
TXT_HOMEWORK_SECTION = "\u52a0\u6cb9\u7ad9\u4f5c\u4e1a"
TXT_SUMMARY_NAME = "summary.xlsx"


def normalize_text(value) -> str:
    return "" if value is None else str(value).strip()


def infer_lecture_no(path: Path) -> int:
    match = re.search(r"lecture(\d+)", path.stem.lower())
    if not match:
        raise ValueError(f"Could not infer lecture number from filename: {path.name}")
    return int(match.group(1))


def header_test_col(lecture_no: int) -> str:
    return f"\u7b2c{lecture_no}\u8bb2\u6d4b\u8bd5"


def header_homework_col(lecture_no: int) -> str:
    return f"\u7b2c{lecture_no}\u8bb2\u4f5c\u4e1a"


def sorted_unique_main_questions(raw_text: str) -> str:
    text = normalize_text(raw_text)
    if not text:
        return ""
    if text in {"0", "\u5168\u5bf9"}:
        return "0"

    text = (
        text.replace("\uff08", "(")
        .replace("\uff09", ")")
        .replace("\uff1b", ";")
        .replace("\uff0c", ",")
        .replace("\u3001", ",")
    )
    text = re.sub(r"\([^)]*\)", "", text)
    nums = re.findall(r"\d+", text)
    if not nums:
        return ""

    seen: set[str] = set()
    ordered: list[str] = []
    for num in nums:
        if num == "0":
            continue
        if num not in seen:
            seen.add(num)
            ordered.append(num)
    if not ordered:
        return "0" if "0" in nums else ""
    return "\uff1b".join(ordered)


@dataclass
class ParsedLecture:
    lecture_no: int
    test_records: dict[str, str]
    homework_records: dict[str, str]


@dataclass
class RawScoreLayout:
    header_row: int
    name_col: int
    score_col: int | None
    test_wrong_col: int
    homework_wrong_col: int | None


def find_first_matching_col(ws, row_idx: int, candidates: list[str], start_col: int = 1) -> int | None:
    wanted = {normalize_text(x) for x in candidates}
    for col_idx in range(start_col, ws.max_column + 1):
        value = normalize_text(ws.cell(row=row_idx, column=col_idx).value)
        if value in wanted:
            return col_idx
    return None


def find_first_matching_col_in_rows(
    ws,
    row_start: int,
    row_end: int,
    candidates: list[str],
    start_col: int = 1,
) -> int | None:
    for row_idx in range(row_start, row_end + 1):
        col_idx = find_first_matching_col(ws, row_idx, candidates, start_col)
        if col_idx is not None:
            return col_idx
    return None


def find_header_row(ws) -> int | None:
    for row_idx in range(1, min(ws.max_row, 20) + 1):
        score_col = find_first_matching_col(ws, row_idx, [TXT_SCORE], 1)
        wrong_col = find_first_matching_col(ws, row_idx, [TXT_WRONG_QIDS], 1)
        if score_col is not None and wrong_col is not None:
            return row_idx
    return None


def find_homework_wrong_col(ws, header_row: int, test_wrong_col: int) -> int | None:
    section_col = find_first_matching_col_in_rows(ws, 1, header_row, [TXT_HOMEWORK_SECTION], 1)
    if section_col is None:
        section_col = test_wrong_col + 1
    return find_first_matching_col(ws, header_row, [TXT_WRONG_QIDS], section_col)


def detect_raw_score_layout(ws, path: Path) -> RawScoreLayout:
    header_row = find_header_row(ws)
    if header_row is None:
        raise ValueError(f"Could not detect required columns in {path}")

    name_col = find_first_matching_col(ws, header_row, [TXT_NAME, TXT_STUDENT_NAME], 1)
    if name_col is None:
        name_col = find_first_matching_col_in_rows(ws, 1, header_row, [TXT_NAME, TXT_STUDENT_NAME], 1)

    score_col = find_first_matching_col(ws, header_row, [TXT_SCORE], 1)
    test_wrong_col = None if score_col is None else find_first_matching_col(ws, header_row, [TXT_WRONG_QIDS], score_col + 1)
    if test_wrong_col is None:
        test_wrong_col = find_first_matching_col(ws, header_row, [TXT_WRONG_QIDS], 1)

    if name_col is None or test_wrong_col is None:
        raise ValueError(f"Could not detect required columns in {path}")

    homework_wrong_col = find_homework_wrong_col(ws, header_row, test_wrong_col)
    if homework_wrong_col == test_wrong_col:
        homework_wrong_col = None

    return RawScoreLayout(
        header_row=header_row,
        name_col=name_col,
        score_col=score_col,
        test_wrong_col=test_wrong_col,
        homework_wrong_col=homework_wrong_col,
    )


def is_helper_row_name(name: str) -> bool:
    return name in {"辅助行", "辅助"} or name.startswith("辅助行")


def parse_raw_score_workbook(path: Path) -> ParsedLecture:
    lecture_no = infer_lecture_no(path)
    wb = openpyxl.load_workbook(path, data_only=True)
    try:
        return parse_raw_score_sheet(wb.worksheets[0], path, lecture_no)
    finally:
        wb.close()


def parse_raw_score_sheet(ws, path: Path, lecture_no: int) -> ParsedLecture:
    layout = detect_raw_score_layout(ws, path)

    test_records: dict[str, str] = {}
    homework_records: dict[str, str] = {}
    for row_idx in range(layout.header_row + 1, ws.max_row + 1):
        name = normalize_text(ws.cell(row=row_idx, column=layout.name_col).value)
        if not name or is_helper_row_name(name):
            continue

        score = "" if layout.score_col is None else normalize_text(ws.cell(row=row_idx, column=layout.score_col).value)
        test_value = sorted_unique_main_questions(ws.cell(row=row_idx, column=layout.test_wrong_col).value)
        homework_value = (
            ""
            if layout.homework_wrong_col is None
            else sorted_unique_main_questions(ws.cell(row=row_idx, column=layout.homework_wrong_col).value)
        )
        if not score and not test_value and not homework_value:
            continue

        if test_value:
            test_records[name] = test_value
        if homework_value:
            homework_records[name] = homework_value

    return ParsedLecture(lecture_no=lecture_no, test_records=test_records, homework_records=homework_records)


def discover_raw_score_lectures(raw_dir: Path) -> tuple[list[ParsedLecture], list[dict]]:
    candidates: dict[int, list[tuple[int, Path, str, ParsedLecture]]] = defaultdict(list)
    for path in sorted(raw_dir.glob("*.xlsx")):
        if path.name.startswith(("~$", ".~")):
            continue
        wb = openpyxl.load_workbook(path, data_only=True)
        try:
            for index, ws in enumerate(wb.worksheets):
                if find_header_row(ws) is None:
                    continue
                lecture_no = None
                for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 2)):
                    for cell in row:
                        match = re.search(r"第\s*(\d+)\s*讲", normalize_text(cell.value))
                        if match:
                            lecture_no = int(match.group(1))
                            break
                    if lecture_no is not None:
                        break
                if lecture_no is None and index == 0:
                    try:
                        lecture_no = infer_lecture_no(path)
                    except ValueError:
                        pass
                if lecture_no is None:
                    raise ValueError(f"Could not infer lecture number from {path.name} [{ws.title}]")
                canonical_name = f"lecture{lecture_no}_raw_scores.xlsx"
                priority = 2 if path.name == canonical_name else 1 if path.name.startswith(f"lecture{lecture_no}_raw_scores") else 0
                parsed = parse_raw_score_sheet(ws, path, lecture_no)
                candidates[lecture_no].append((priority, path, ws.title, parsed))
        finally:
            wb.close()

    parsed_lectures: list[ParsedLecture] = []
    sources: list[dict] = []
    for lecture_no, items in sorted(candidates.items()):
        items.sort(key=lambda item: (-item[0], item[1].name, item[2]))
        priority, path, sheet, parsed = items[0]
        for other_priority, other_path, other_sheet, other in items[1:]:
            if other_priority == priority and other != parsed:
                raise ValueError(
                    f"Conflicting lecture {lecture_no} records: {path.name} [{sheet}] and "
                    f"{other_path.name} [{other_sheet}]. Keep one authoritative source."
                )
        parsed_lectures.append(parsed)
        sources.append({
            "lecture_no": lecture_no,
            "file": path.name,
            "sheet": sheet,
            "test_records": len(parsed.test_records),
            "homework_records": len(parsed.homework_records),
            "other_copies": [
                {"file": other_path.name, "sheet": other_sheet, "identical_records": other == parsed}
                for _, other_path, other_sheet, other in items[1:]
            ],
        })
    return parsed_lectures, sources


def lecture_columns(max_lecture_no: int) -> list[str]:
    columns = [TXT_STUDENT_NAME]
    for lecture_no in range(1, max_lecture_no + 1):
        columns.append(header_test_col(lecture_no))
        columns.append(header_homework_col(lecture_no))
    return columns


def read_summary_rows(path: Path) -> tuple[list[str], dict[str, dict[str, str]]]:
    if not path.exists():
        return [], {}

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [normalize_text(ws.cell(row=1, column=col).value) for col in range(1, ws.max_column + 1)]
    rows: dict[str, dict[str, str]] = {}
    for row_idx in range(2, ws.max_row + 1):
        name = normalize_text(ws.cell(row=row_idx, column=1).value)
        if not name:
            continue
        row_map: dict[str, str] = {}
        for col_idx, header in enumerate(headers[1:], start=2):
            if not header:
                continue
            value = normalize_text(ws.cell(row=row_idx, column=col_idx).value)
            row_map[header] = value
        rows[name] = row_map
    return headers, rows


def build_summary_rows(
    parsed_lectures: list[ParsedLecture],
) -> tuple[list[str], dict[str, dict[str, str]]]:
    rows: dict[str, dict[str, str]] = {}
    max_lecture = max((lecture.lecture_no for lecture in parsed_lectures), default=1)

    for lecture in parsed_lectures:
        test_col = header_test_col(lecture.lecture_no)
        for student, wrong_text in lecture.test_records.items():
            rows.setdefault(student, {})[test_col] = wrong_text

        if lecture.lecture_no > 1:
            homework_col = header_homework_col(lecture.lecture_no - 1)
            for student, wrong_text in lecture.homework_records.items():
                rows.setdefault(student, {})[homework_col] = wrong_text

    return lecture_columns(max_lecture), rows


def write_summary(path: Path, headers: list[str], rows: dict[str, dict[str, str]]) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    for col_idx, header in enumerate(headers, start=1):
        ws.cell(row=1, column=col_idx).value = header

    for row_idx, student in enumerate(sorted(rows.keys()), start=2):
        ws.cell(row=row_idx, column=1).value = student
        row_map = rows[student]
        for col_idx, header in enumerate(headers[1:], start=2):
            ws.cell(row=row_idx, column=col_idx).value = row_map.get(header, "")

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def build_class_summary(class_dir: Path) -> Path | None:
    raw_dir = class_dir / "raw_scores"
    if not raw_dir.exists():
        return None

    parsed, sources = discover_raw_score_lectures(raw_dir)
    if not parsed:
        return None

    summary_path = class_dir / "wrong_question_summary" / TXT_SUMMARY_NAME
    headers, rows = build_summary_rows(parsed)
    write_summary(summary_path, headers, rows)
    (summary_path.parent / "input_sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary_path


def non_empty_value_count(row_map: dict[str, str]) -> int:
    return sum(1 for key, value in row_map.items() if key != TXT_STUDENT_NAME and normalize_text(value) != "")


def dedupe_across_classes(class_dirs: list[Path]) -> list[Path]:
    summaries: dict[str, tuple[list[str], dict[str, dict[str, str]], Path]] = {}
    for class_dir in class_dirs:
        summary_path = class_dir / "wrong_question_summary" / TXT_SUMMARY_NAME
        headers, rows = read_summary_rows(summary_path)
        if headers:
            summaries[class_dir.name] = (headers, rows, summary_path)

    student_locations: dict[str, list[str]] = defaultdict(list)
    for class_name, (_, rows, _) in summaries.items():
        for student in rows.keys():
            student_locations[student].append(class_name)

    ordered_classes = sorted(summaries.keys())
    for student, class_names in student_locations.items():
        if len(class_names) < 2:
            continue

        def score_key(class_name: str):
            row_map = summaries[class_name][1][student]
            return (non_empty_value_count(row_map), -ordered_classes.index(class_name))

        winner = max(class_names, key=score_key)
        winner_row = summaries[winner][1][student]

        for class_name in class_names:
            if class_name == winner:
                continue
            loser_row = summaries[class_name][1][student]
            for header, value in loser_row.items():
                if normalize_text(winner_row.get(header, "")) == "" and normalize_text(value) != "":
                    winner_row[header] = value
            del summaries[class_name][1][student]

    written: list[Path] = []
    for _, (headers, rows, summary_path) in summaries.items():
        write_summary(summary_path, headers, rows)
        written.append(summary_path)
    return written


def ensure_resource_dirs(class_type_root: Path) -> None:
    materials = class_type_root / "materials" / "question_sources"
    materials.mkdir(parents=True, exist_ok=True)
    lecture_map = materials / "lecture_map.txt"
    if not lecture_map.exists():
        lecture_map.write_text(
            "# lecture_no,test_start_page,homework_start_page\n",
            encoding="utf-8",
        )

    for class_dir in sorted((class_type_root / "classes").glob("*")):
        if class_dir.is_dir():
            (class_dir / "cover").mkdir(parents=True, exist_ok=True)


def run_wrong_question_summary_workflow(class_type_root: str) -> dict:
    return run_wrong_question_summary_workflow_with_options(class_type_root, dedupe=False)


def run_wrong_question_summary_workflow_with_options(
    class_type_root: str,
    dedupe: bool = False,
) -> dict:
    root = Path(class_type_root)
    classes_dir = root / "classes"
    if not classes_dir.exists():
        raise FileNotFoundError(f"Classes directory not found: {classes_dir}")

    ensure_resource_dirs(root)

    class_dirs = sorted([path for path in classes_dir.iterdir() if path.is_dir()], key=lambda p: p.name.lower())
    built: list[str] = []
    for class_dir in class_dirs:
        summary = build_class_summary(class_dir)
        if summary is not None:
            built.append(str(summary))

    deduped = [str(path) for path in dedupe_across_classes(class_dirs)] if dedupe else []
    return {"built": built, "deduped": deduped}


def parse_args():
    parser = argparse.ArgumentParser(description="Build per-class wrong-question summaries and dedupe them within one class type.")
    parser.add_argument("class_type_root", help="Path to a class-type root such as <workspace_root>/phy1.")
    parser.add_argument("--dedupe", action="store_true", help="Also dedupe duplicate students across classes after all per-class summaries are built.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_wrong_question_summary_workflow_with_options(
        args.class_type_root,
        dedupe=args.dedupe,
    )
    for item in result["deduped"] or result["built"]:
        print(item)
