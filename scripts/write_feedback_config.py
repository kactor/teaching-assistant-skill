from __future__ import annotations

import argparse
import json
from pathlib import Path

from openpyxl import load_workbook


def load_payload(payload_path: str) -> dict:
    path = Path(payload_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Payload must be a JSON object.")
    return data


def normalize_key(value) -> str:
    return "" if value is None else str(value).strip()


def write_sheet1(ws, payload: dict) -> None:
    supported_keys = [
        "lecture_no",
        "intro_full",
        "intro_high",
        "intro_medium",
        "intro_low",
        "parent_focus",
        "parent_focus_full",
        "parent_focus_high",
        "parent_focus_medium",
        "parent_focus_low",
    ]
    values = {key: payload.get(key, "") for key in supported_keys if key in payload or key != "intro_full"}
    if "full_score" in payload:
        values["full_score"] = payload["full_score"]

    row_by_key: dict[str, int] = {}
    for row in range(2, ws.max_row + 1):
        key = normalize_key(ws.cell(row=row, column=1).value)
        if key:
            row_by_key[key] = row

    for key, value in values.items():
        if key not in row_by_key:
            if key not in payload:
                continue
            row_by_key[key] = ws.max_row + 1
            ws.cell(row=row_by_key[key], column=1).value = key
        ws.cell(row=row_by_key[key], column=2).value = value


def write_sheet2(ws, payload: dict) -> None:
    sheet2 = payload.get("sheet2", {})
    if not isinstance(sheet2, dict):
        raise ValueError("Payload field 'sheet2' must be an object mapping question keys to text.")

    for row in range(2, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            ws.cell(row=row, column=col).value = None

    next_row = 2
    has_structured_entry = any(isinstance(value, dict) for value in sheet2.values())
    if has_structured_entry:
        ws.cell(row=1, column=3).value = "家长摘要"
        ws.cell(row=1, column=4).value = "助教处理事实"
        ws.cell(row=1, column=5).value = "重点题型"
        ws.cell(row=1, column=6).value = "核心理解"
    # Keep the original two-column format compatible. New payloads may use an
    # object with a long internal explanation and a short parent-facing summary.
    for qid, value in sheet2.items():
        qid = normalize_key(qid)
        if not qid:
            continue
        row = next_row
        next_row += 1
        ws.cell(row=row, column=1).value = qid
        if isinstance(value, dict):
            explanation = value.get("explanation", value.get("解析文本", ""))
            parent_summary = value.get("parent_summary", value.get("家长摘要", ""))
            action_fact = value.get("assistant_action", value.get("助教处理事实", ""))
            focus_type = value.get("focus_type", value.get("重点题型", ""))
            core_understanding = value.get("core_understanding", value.get("核心理解", ""))
            ws.cell(row=row, column=2).value = explanation
            ws.cell(row=row, column=3).value = parent_summary
            ws.cell(row=row, column=4).value = action_fact
            ws.cell(row=row, column=5).value = focus_type
            ws.cell(row=row, column=6).value = core_understanding
        else:
            ws.cell(row=row, column=2).value = value


def write_feedback_config(workbook_path: str, payload_path: str, output_path: str | None = None) -> Path:
    payload = load_payload(payload_path)
    src = Path(workbook_path)
    dst = Path(output_path) if output_path else src

    wb = load_workbook(src)
    if "Sheet1" not in wb.sheetnames or "Sheet2" not in wb.sheetnames:
        raise ValueError("Workbook must contain Sheet1 and Sheet2.")

    write_sheet1(wb["Sheet1"], payload)
    write_sheet2(wb["Sheet2"], payload)

    dst.parent.mkdir(parents=True, exist_ok=True)
    wb.save(dst)
    return dst


def parse_args():
    parser = argparse.ArgumentParser(description="Write structured feedback config content into an Excel workbook.")
    parser.add_argument("workbook_path", help="Path to the copied lecture config workbook.")
    parser.add_argument("payload_path", help="Path to a UTF-8 JSON payload file.")
    parser.add_argument("--output", dest="output_path", help="Optional output workbook path. Defaults to in-place.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    output = write_feedback_config(args.workbook_path, args.payload_path, args.output_path)
    print(output)
