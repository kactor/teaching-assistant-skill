from __future__ import annotations

import argparse
import json
import re
import tempfile
from copy import copy
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


STAR = "\U0001f31f"
TXT_LECTURE_COLUMN = "\u8bb2\u6b21"
TXT_SUMMARY_COLUMN = "\u603b\u7ed3\u6587\u5b57"
TXT_TODAY_PREFIX = "\u4eca\u65e5\u5b66\u4e60\u7b2c"
TXT_LECTURE = "\u8bb2"
TXT_TITLE_DASH = "\u2014\u2014"
TXT_KEY_POINTS = "\u672c\u8282\u91cd\u70b9"
TXT_LEARNING_KEYS = "\u5b66\u4e60\u5173\u952e"
TXT_HOMEWORK = "\u8bfe\u540e\u4f5c\u4e1a"
TXT_TEST_STATUS = "\u8bfe\u524d\u6d4b\u60c5\u51b5"
TXT_PENDING = "\u5f85\u7edf\u8ba1"
TXT_GAS_STATION = "\u52a0\u6cb9\u7ad9"
VALID_SOURCE_KINDS = {"lecture", "homework"}
VALID_TITLE_ORIGINS = {"source", "inferred"}


def normalize_text(value) -> str:
    return "" if value is None else str(value).strip()


def lecture_label(lecture_no: int) -> str:
    return f"\u7b2c{lecture_no}{TXT_LECTURE}"


def normalize_bullet(value, field_name: str) -> str:
    text = normalize_text(value)
    text = re.sub(r"^\s*\d+\s*[\u3001.\uff0e)\uff09]\s*", "", text)
    if not text:
        raise ValueError(f"{field_name} contains an empty item")
    if "\n" in text or "\r" in text:
        raise ValueError(f"{field_name} items must be single-line sentences")
    if not text.endswith(("\u3002", "\uff01", "\uff1f", "\uff1b", ".", "!", "?", ";")):
        text += "\u3002"
    return text


def parse_text_list(raw, field_name: str, minimum: int, maximum: int) -> list[str]:
    if not isinstance(raw, list):
        raise ValueError(f"{field_name} must be a JSON list")
    values = [normalize_bullet(item, field_name) for item in raw]
    if not minimum <= len(values) <= maximum:
        raise ValueError(f"{field_name} must contain {minimum}-{maximum} items")
    return values


@dataclass(frozen=True)
class LectureSummary:
    lecture_no: int
    source_pages: tuple[int, int]
    title: str
    title_origin: str
    key_points: list[str]
    learning_keys: list[str]
    homework: str


def parse_lecture(raw: dict) -> LectureSummary:
    if not isinstance(raw, dict):
        raise ValueError("Each lectures item must be a JSON object")

    lecture_no = raw.get("lecture_no")
    if not isinstance(lecture_no, int) or isinstance(lecture_no, bool) or lecture_no <= 0:
        raise ValueError("lecture_no must be a positive integer")

    source_pages = raw.get("source_pages")
    if (
        not isinstance(source_pages, list)
        or len(source_pages) != 2
        or any(not isinstance(value, int) or isinstance(value, bool) for value in source_pages)
        or source_pages[0] <= 0
        or source_pages[0] > source_pages[1]
    ):
        raise ValueError(f"Lecture {lecture_no}: source_pages must be [start, end]")

    title = normalize_text(raw.get("title"))
    if not title:
        raise ValueError(f"Lecture {lecture_no}: title is required")
    if "\n" in title or "\r" in title:
        raise ValueError(f"Lecture {lecture_no}: title must be one line")
    if TXT_TODAY_PREFIX in title or TXT_TITLE_DASH in title:
        raise ValueError(
            f"Lecture {lecture_no}: title must contain only the text after the title dash"
        )

    title_origin = normalize_text(raw.get("title_origin"))
    if title_origin not in VALID_TITLE_ORIGINS:
        raise ValueError(
            f"Lecture {lecture_no}: title_origin must be source or inferred"
        )

    key_points = parse_text_list(raw.get("key_points"), "key_points", 2, 4)
    learning_keys = parse_text_list(raw.get("learning_keys"), "learning_keys", 2, 3)
    homework = normalize_text(raw.get("homework")) or f"{lecture_label(lecture_no)}{TXT_GAS_STATION}"
    if "\n" in homework or "\r" in homework:
        raise ValueError(f"Lecture {lecture_no}: homework must be one line")

    return LectureSummary(
        lecture_no=lecture_no,
        source_pages=(source_pages[0], source_pages[1]),
        title=title,
        title_origin=title_origin,
        key_points=key_points,
        learning_keys=learning_keys,
        homework=homework,
    )


def load_payload(path: Path) -> tuple[str | None, list[LectureSummary]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Payload root must be a JSON object")

    source_kind = normalize_text(payload.get("source_kind"))
    if source_kind not in VALID_SOURCE_KINDS:
        raise ValueError("source_kind must be lecture or homework")

    raw_lectures = payload.get("lectures")
    if not isinstance(raw_lectures, list) or not raw_lectures:
        raise ValueError("lectures must be a non-empty JSON list")

    lectures = [parse_lecture(item) for item in raw_lectures]
    lecture_numbers = [item.lecture_no for item in lectures]
    if len(set(lecture_numbers)) != len(lecture_numbers):
        raise ValueError("lecture_no values must be unique")
    expected = list(range(lecture_numbers[0], lecture_numbers[-1] + 1))
    if lecture_numbers != expected:
        raise ValueError(
            f"Lecture range must be continuous; got {lecture_numbers}, expected {expected}"
        )

    sheet_name = normalize_text(payload.get("sheet_name")) or None
    if sheet_name is not None:
        if len(sheet_name) > 31 or re.search(r"[\\/*?:\[\]]", sheet_name):
            raise ValueError("sheet_name is not a valid Excel worksheet name")

    return sheet_name, lectures


def build_summary_text(lecture: LectureSummary) -> str:
    lines = [
        f"{STAR}{STAR}{TXT_TODAY_PREFIX}{lecture.lecture_no}{TXT_LECTURE}{TXT_TITLE_DASH}{lecture.title}",
        f"{STAR}{TXT_KEY_POINTS}",
    ]
    lines.extend(f"{index}\u3001{text}" for index, text in enumerate(lecture.key_points, start=1))
    lines.append(f"{STAR}{TXT_LEARNING_KEYS}")
    lines.extend(f"{index}\u3001{text}" for index, text in enumerate(lecture.learning_keys, start=1))
    lines.extend(
        [
            f"{STAR}{TXT_HOMEWORK}",
            lecture.homework,
            f"{STAR}{TXT_TEST_STATUS}",
            TXT_PENDING,
        ]
    )
    return "\n".join(lines)


def copy_cell_style(source, target) -> None:
    target._style = copy(source._style)
    target.number_format = source.number_format
    target.protection = copy(source.protection)


def create_default_workbook(sheet_name: str | None):
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name or "Daily Summary"
    worksheet.sheet_view.showGridLines = False
    worksheet.column_dimensions["A"].width = 12
    worksheet.column_dimensions["B"].width = 95
    worksheet.row_dimensions[1].height = 24

    dark_blue = "FF1F4E78"
    light_blue = "FFEAF2F8"
    thin_blue = Side(style="thin", color=dark_blue)
    header_border = Border(bottom=thin_blue)

    for cell in worksheet[1][:2]:
        cell.font = Font(name="Calibri", size=12, bold=True, color="FFFFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor=dark_blue)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = header_border

    left_cell = worksheet["A2"]
    left_cell.font = Font(name="Microsoft YaHei", size=11, bold=True, color="FF203864")
    left_cell.fill = PatternFill(fill_type="solid", fgColor=light_blue)
    left_cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
    left_cell.border = header_border

    right_cell = worksheet["B2"]
    right_cell.font = Font(name="Microsoft YaHei", size=11, color="FF000000")
    right_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    right_cell.border = header_border
    return workbook, worksheet


def prepare_workbook(template_path: Path | None, sheet_name: str | None):
    if template_path is None:
        return create_default_workbook(sheet_name)

    workbook = openpyxl.load_workbook(template_path)
    worksheet = workbook[workbook.sheetnames[0]]
    if normalize_text(worksheet["A1"].value) != TXT_LECTURE_COLUMN:
        raise ValueError(f"Template A1 must be {TXT_LECTURE_COLUMN}")
    if normalize_text(worksheet["B1"].value) != TXT_SUMMARY_COLUMN:
        raise ValueError(f"Template B1 must be {TXT_SUMMARY_COLUMN}")
    if sheet_name:
        worksheet.title = sheet_name
    return workbook, worksheet


def write_workbook(
    payload_path: str,
    output_path: str,
    template_path: str | None = None,
    overwrite: bool = False,
) -> Path:
    payload = Path(payload_path)
    output = Path(output_path)
    template = Path(template_path) if template_path else None

    if not payload.exists():
        raise FileNotFoundError(f"Payload not found: {payload}")
    if template is not None and not template.exists():
        raise FileNotFoundError(f"Template not found: {template}")
    if output.exists() and not overwrite:
        raise FileExistsError(f"Output already exists; pass --overwrite to replace it: {output}")

    sheet_name, lectures = load_payload(payload)
    workbook, worksheet = prepare_workbook(template, sheet_name)

    if worksheet.max_row >= 2:
        left_style_source = copy(worksheet["A2"])
        right_style_source = copy(worksheet["B2"])
        base_row_height = worksheet.row_dimensions[2].height or 260
    else:
        _, style_sheet = create_default_workbook(sheet_name)
        left_style_source = copy(style_sheet["A2"])
        right_style_source = copy(style_sheet["B2"])
        base_row_height = 260

    if worksheet.max_row > 1:
        worksheet.delete_rows(2, worksheet.max_row - 1)
    if worksheet.max_column > 2:
        worksheet.delete_cols(3, worksheet.max_column - 2)

    worksheet["A1"] = TXT_LECTURE_COLUMN
    worksheet["B1"] = TXT_SUMMARY_COLUMN

    for row_index, lecture in enumerate(lectures, start=2):
        left_cell = worksheet.cell(row=row_index, column=1, value=lecture_label(lecture.lecture_no))
        right_cell = worksheet.cell(row=row_index, column=2, value=build_summary_text(lecture))
        copy_cell_style(left_style_source, left_cell)
        copy_cell_style(right_style_source, right_cell)
        line_count = 8 + len(lecture.key_points) + len(lecture.learning_keys)
        worksheet.row_dimensions[row_index].height = max(base_row_height, line_count * 20)

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{output.stem}.", suffix=".xlsx", dir=output.parent, delete=False
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
        workbook.save(temporary_path)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return output


def parse_args():
    parser = argparse.ArgumentParser(
        description="Write a daily-summary workbook from a validated per-lecture JSON payload."
    )
    parser.add_argument("payload_path", help="UTF-8 JSON payload path")
    parser.add_argument("--output", dest="output_path", required=True, help="Output .xlsx path")
    parser.add_argument("--template", dest="template_path", help="Optional daily-summary .xlsx template")
    parser.add_argument("--overwrite", action="store_true", help="Replace an existing output workbook")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = write_workbook(
        payload_path=args.payload_path,
        output_path=args.output_path,
        template_path=args.template_path,
        overwrite=args.overwrite,
    )
    print(result)
