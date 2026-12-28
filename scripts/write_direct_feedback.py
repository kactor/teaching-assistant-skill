from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
GENERATOR_PATH = SCRIPT_DIR / "generate_feedback_from_source.py"
spec = importlib.util.spec_from_file_location("feedback_generator", GENERATOR_PATH)
if spec is None or spec.loader is None:
    raise ImportError(f"Could not load {GENERATOR_PATH}")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


NAME_COLUMN = generator.TXT_STUDENT_NAME
SCORE_COLUMN = generator.TXT_SCORE
WRONG_COLUMN = generator.TXT_WRONG_QIDS
FEEDBACK_COLUMN = generator.TXT_FEEDBACK

FORBIDDEN_PARENT_PHRASES = (
    "先表达开心",
    "表达情绪价值",
    "家长看到会很开心",
    "比较稳",
    "很稳",
    "拿分稳定",
    "状态很稳",
    "抓住一个核心",
    "概念和图形还没有完全接上",
    "孩子需要",
    "等效电流",
    "安培力",
    "右手定则",
    "叠加",
    "合场",
    "分场",
    "第7题一问",
    "前面学过的内容还在",
)


def format_full_score(value) -> str:
    number = float(value)
    return str(int(number)) if number.is_integer() else str(number)


def validate_parent_feedback(name: str, feedback: str, score, full_score) -> None:
    if not feedback.startswith("家长您好，"):
        raise ValueError(f"Feedback for {name} must start with 家长您好，")
    if feedback.count(name) != 1:
        raise ValueError(f"Feedback for {name} must contain the full name exactly once.")
    first_sentence = feedback.split("。", 1)[0]
    later_text = feedback[len(first_sentence) + 1 :]
    if re.search(r"(?<!其)[他她](?!们)", later_text):
        raise ValueError(f"Feedback for {name} must use 孩子 after the first sentence.")
    full_text = format_full_score(full_score)
    if f"/{full_text}" not in first_sentence and f"满分{full_text}分" not in first_sentence:
        raise ValueError(f"Feedback for {name} must include the full score {full_text} in the first sentence.")
    if not feedback.endswith("[太阳][加油]"):
        raise ValueError(f"Feedback for {name} must end with [太阳][加油].")
    for phrase in FORBIDDEN_PARENT_PHRASES:
        if phrase in feedback:
            raise ValueError(f"Feedback for {name} contains forbidden parent-facing wording: {phrase}")
    if re.search(r"先[^。]{0,40}再", feedback):
        raise ValueError(f"Feedback for {name} contains a step-by-step instruction chain.")
    groups = re.findall(r"第([0-9、，,]+)题", feedback)
    question_numbers = []
    for group in groups:
        question_numbers.extend(re.findall(r"\d+", group))
    if len(set(question_numbers)) > 3:
        raise ValueError(f"Feedback for {name} mentions more than three question numbers.")


def load_direct_payload(path: str | Path) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = data.get("students", data) if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        raise ValueError("Direct feedback JSON must contain a students mapping.")

    result: dict[str, str] = {}
    for name, value in entries.items():
        if isinstance(value, dict):
            value = value.get("feedback", "")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every direct feedback entry needs a student name.")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Feedback is empty for {name}.")
        result[name.strip()] = value.strip()
    return result


def write_direct_feedback(
    score_path: str,
    student_feedback_path: str,
    output_path: str,
    score_sheet=0,
) -> Path:
    scores, _ = generator.load_score_table(score_path, sheet_name=score_sheet)
    feedback_by_name = load_direct_payload(student_feedback_path)
    score_names = set(scores[NAME_COLUMN].astype(str).str.strip())
    payload_names = set(feedback_by_name)
    missing = score_names - payload_names
    extra = payload_names - score_names
    if missing:
        raise ValueError(f"Direct feedback is missing students: {sorted(missing)}")
    if extra:
        raise ValueError(f"Direct feedback has unknown students: {sorted(extra)}")

    full_score = None
    try:
        _, full_score = generator.load_score_table(score_path, sheet_name=score_sheet)
    except Exception:
        full_score = None
    if full_score is None:
        raise ValueError("Could not determine full_score from the raw score workbook.")
    for name, feedback in feedback_by_name.items():
        validate_parent_feedback(name, feedback, scores.loc[scores[NAME_COLUMN].astype(str).str.strip() == name, SCORE_COLUMN].iloc[0], full_score)

    output = pd.DataFrame(
        {
            NAME_COLUMN: scores[NAME_COLUMN].astype(str).str.strip(),
            SCORE_COLUMN: scores[SCORE_COLUMN],
            WRONG_COLUMN: scores[WRONG_COLUMN],
            FEEDBACK_COLUMN: [feedback_by_name[name] for name in scores[NAME_COLUMN].astype(str).str.strip()],
        }
    )
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    output.to_excel(destination, index=False)
    return destination


def parse_args():
    parser = argparse.ArgumentParser(description="Write agent-generated per-student feedback without a lecture config workbook.")
    parser.add_argument("score_path")
    parser.add_argument("student_feedback_path", help="UTF-8 JSON containing a students-to-feedback mapping.")
    parser.add_argument("output_path")
    parser.add_argument("--sheet", default=0)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
    print(write_direct_feedback(args.score_path, args.student_feedback_path, args.output_path, sheet))
