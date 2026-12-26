from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

import openpyxl


SCRIPT_DIR = Path(__file__).resolve().parent


def load_module(module_name: str, file_name: str):
    path = SCRIPT_DIR / file_name
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


feedback_mod = load_module("feedback_mod_for_summary", "generate_feedback_from_source.py")

TXT_LECTURE = "\u7B2C{n}\u8BB2"
TXT_SCORE_HEADER = "\U0001F31F\u8BFE\u524D\u6D4B\u60C5\u51B5\uFF08\u6EE1\u5206{score}\u5206\uFF09:"
TXT_SCORE_PENDING = "\U0001F31F\u8BFE\u524D\u6D4B\u60C5\u51B5\n\u5F85\u7EDF\u8BA1"
TXT_TOP_LINE = "\u6700\u9AD8\u5206\uFF1A{names}\u540C\u5B66{score}\u5206[\u5E86\u795D][\u5E86\u795D]"
TXT_AVG_LINE = "\u5E73\u5747\u5206\uFF1A{score}\u5206"
TXT_SCORE_MARKER = "\U0001F31F\u8BFE\u524D\u6D4B\u60C5\u51B5"


def lecture_label(lecture_no: int) -> str:
    return TXT_LECTURE.format(n=lecture_no)


def normalize_text(value) -> str:
    return "" if value is None else str(value).strip()


def load_summary_text(summary_workbook_path: str, lecture_no: int) -> str:
    path = Path(summary_workbook_path)
    target = lecture_label(lecture_no)
    if path.suffix.lower() in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8").strip()
        expected_title = f"\u4eca\u65e5\u5b66\u4e60{target}\u2014\u2014"
        if not text or expected_title not in text.splitlines()[0]:
            raise ValueError(f"Summary text must start with the lesson title for {target}.")
        return text
    wb = openpyxl.load_workbook(summary_workbook_path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    for row in ws.iter_rows(min_row=2, values_only=True):
        if normalize_text(row[0]) == target:
            text = normalize_text(row[1])
            if not text:
                raise ValueError(f"No summary text found for {target}.")
            return text
    raise ValueError(f"Could not find {target} in summary workbook.")


def format_score_number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def build_score_block(raw_score_workbook_path: str) -> str:
    df, detected_full_score = feedback_mod.load_score_table(raw_score_workbook_path, sheet_name=0)
    if df.empty:
        return TXT_SCORE_PENDING

    scores = df[feedback_mod.TXT_SCORE].astype(float)
    max_score = scores.max()
    avg_score = scores.mean()
    top_names = df.loc[scores == max_score, feedback_mod.TXT_STUDENT_NAME].astype(str).tolist()
    name_text = "\u3001".join(top_names)
    full_score = detected_full_score if detected_full_score is not None else max_score

    score_header = TXT_SCORE_HEADER.format(score=format_score_number(full_score))
    top_line = TXT_TOP_LINE.format(names=name_text, score=format_score_number(max_score))
    avg_line = TXT_AVG_LINE.format(score=f"{avg_score:.2f}")
    return "\n".join([score_header, top_line, avg_line])


def merge_summary_and_scores(summary_text: str, score_block: str) -> str:
    lines = summary_text.splitlines()
    for idx, line in enumerate(lines):
        if line.startswith(TXT_SCORE_MARKER):
            return "\n".join(lines[:idx] + [score_block])
    return summary_text.rstrip() + "\n" + score_block


def default_output_path(raw_score_workbook_path: str, lecture_no: int) -> Path:
    raw_path = Path(raw_score_workbook_path)
    class_dir = raw_path.parent.parent
    return class_dir / "class_posts" / f"lecture{lecture_no}_class_summary.txt"


def run_class_summary_workflow(
    summary_workbook_path: str,
    raw_score_workbook_path: str,
    lecture_no: int,
    output_path: str | None = None,
) -> dict:
    summary_text = load_summary_text(summary_workbook_path, lecture_no)
    score_block = build_score_block(raw_score_workbook_path)
    final_text = merge_summary_and_scores(summary_text, score_block)

    output = Path(output_path) if output_path else default_output_path(raw_score_workbook_path, lecture_no)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(final_text, encoding="utf-8")
    return {"output_path": str(output), "text": final_text}


def parse_args():
    parser = argparse.ArgumentParser(description="Generate the class summary text for one lecture.")
    parser.add_argument("summary_workbook_path", help="Path to the daily study summary workbook or UTF-8 lesson-summary text.")
    parser.add_argument("raw_score_workbook_path", help="Path to the class raw score workbook.")
    parser.add_argument("lecture_no", type=int, help="Lecture number, e.g. 4.")
    parser.add_argument("--output", dest="output_path", help="Optional output text path.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_class_summary_workflow(
        summary_workbook_path=args.summary_workbook_path,
        raw_score_workbook_path=args.raw_score_workbook_path,
        lecture_no=args.lecture_no,
        output_path=args.output_path,
    )
    print(result["output_path"])
