from __future__ import annotations

import argparse
import importlib.util
import shutil
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
BUNDLED_TEMPLATE_PATH = SCRIPT_DIR.parent / "assets" / "feedback_template.xlsx"


def load_module(module_name: str, file_name: str):
    path = SCRIPT_DIR / file_name
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


write_feedback_config_mod = load_module("write_feedback_config_mod", "write_feedback_config.py")
generate_feedback_mod = load_module("generate_feedback_mod", "generate_feedback_from_source.py")
direct_feedback_mod = load_module("direct_feedback_mod", "write_direct_feedback.py")


def infer_lecture_number(path: Path) -> int | None:
    stem = path.stem.lower()
    for pattern in (r"lecture(\d+)", r"lecture_(\d+)", r"lec(\d+)"):
        import re

        match = re.search(pattern, stem)
        if match:
            return int(match.group(1))
    return None


def default_output_name(raw_score_path: Path) -> str:
    lecture_no = infer_lecture_number(raw_score_path)
    if lecture_no is not None:
        return f"lecture{lecture_no}_parent_feedback.xlsx"
    return f"{raw_score_path.stem}_parent_feedback.xlsx"


def default_config_name(raw_score_path: Path) -> str:
    lecture_no = infer_lecture_number(raw_score_path)
    if lecture_no is not None:
        return f"lecture{lecture_no}_config.xlsx"
    return f"{raw_score_path.stem}_config.xlsx"


def default_config_output_path(raw_score_path: Path) -> Path:
    for parent in raw_score_path.parents:
        if parent.name == "classes":
            return parent.parent / "materials" / "lecture_configs" / default_config_name(raw_score_path)
    return raw_score_path.parent.parent / "materials" / "lecture_configs" / default_config_name(raw_score_path)


def run_feedback_workflow(
    raw_score_path: str,
    lecture_config_path: str | None,
    feedback_output_path: str | None,
    template_path: str | None = None,
    payload_path: str | None = None,
    created_config_path: str | None = None,
    score_sheet=0,
    student_overrides_path: str | None = None,
    personalized_only: bool = False,
    parent_status: bool = False,
    student_feedback_path: str | None = None,
):
    raw_path = Path(raw_score_path)
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw score workbook not found: {raw_path}")

    if student_feedback_path is not None:
        if any((lecture_config_path, template_path, payload_path, created_config_path, personalized_only)):
            raise ValueError("Direct student feedback cannot be combined with a lecture config, payload, or personalized-only mode.")
        output_path = Path(feedback_output_path) if feedback_output_path else raw_path.parent.parent / "feedback_outputs" / default_output_name(raw_path)
        direct_feedback_mod.write_direct_feedback(str(raw_path), student_feedback_path, str(output_path), score_sheet)
        return {
            "config_path": None,
            "feedback_output_path": str(output_path),
            "feedback_text_output_path": None,
        }

    config_path = Path(lecture_config_path) if lecture_config_path else None

    if personalized_only:
        if any((lecture_config_path, template_path, payload_path, created_config_path)):
            raise ValueError("Personalized-only mode uses student overrides without a shared lecture config or payload.")
        ready_config = None
    elif config_path is not None and config_path.exists():
        ready_config = config_path
        if payload_path is not None:
            payload = Path(payload_path)
            if not payload.exists():
                raise FileNotFoundError(f"Payload JSON not found: {payload}")
            write_feedback_config_mod.write_feedback_config(str(ready_config), str(payload), str(ready_config))
    else:
        if payload_path is None:
            raise ValueError(
                "Missing lecture config workbook. Provide payload_path to create one; "
                "template_path is optional because the skill includes a bundled fallback template."
            )

        template = Path(template_path) if template_path is not None else BUNDLED_TEMPLATE_PATH
        payload = Path(payload_path)
        if not template.exists():
            raise FileNotFoundError(f"Template workbook not found: {template}")
        if not payload.exists():
            raise FileNotFoundError(f"Payload JSON not found: {payload}")

        if created_config_path:
            ready_config = Path(created_config_path)
        elif config_path is not None:
            ready_config = config_path
        else:
            ready_config = default_config_output_path(raw_path)

        ready_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(template, ready_config)
        write_feedback_config_mod.write_feedback_config(str(ready_config), str(payload), str(ready_config))

    if feedback_output_path:
        output_path = Path(feedback_output_path)
    else:
        output_path = raw_path.parent.parent / "feedback_outputs" / default_output_name(raw_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    generate_feedback_mod.generate_feedback(
        str(raw_path),
        str(ready_config) if ready_config is not None else None,
        str(output_path),
        score_sheet=score_sheet,
        student_overrides_path=student_overrides_path,
        personalized_only=personalized_only,
        parent_status=parent_status,
    )

    return {
        "config_path": str(ready_config) if ready_config is not None else None,
        "feedback_output_path": str(output_path),
        "feedback_text_output_path": str(output_path.with_suffix(".txt")) if personalized_only else None,
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Run the end-to-end parent feedback workflow.")
    parser.add_argument("raw_score_path", help="Path to the raw score workbook.")
    parser.add_argument("--lecture-config", dest="lecture_config_path", help="Existing lecture config workbook path.")
    parser.add_argument("--feedback-output", dest="feedback_output_path", help="Final feedback workbook path.")
    parser.add_argument(
        "--template",
        dest="template_path",
        help="Optional template path for missing configs. Defaults to the skill's bundled clean template.",
    )
    parser.add_argument("--payload", dest="payload_path", help="Legacy UTF-8 JSON payload used to create a lecture config.")
    parser.add_argument("--student-feedback", dest="student_feedback_path", help="UTF-8 JSON containing agent-generated feedback for every student.")
    parser.add_argument("--created-config", dest="created_config_path", help="Output path for a newly created config.")
    parser.add_argument("--sheet", default=0, help="Worksheet name or index, default 0.")
    parser.add_argument(
        "--student-overrides", dest="student_overrides_path",
        help="Optional per-student overrides JSON; otherwise auto-detect lectureN_student_overrides.json next to raw scores.",
    )
    parser.add_argument(
        "--personalized-only", action="store_true",
        help="Use individual feedback for every scored student without creating a shared config; also write a UTF-8 text copy.",
    )
    parser.add_argument(
        "--parent-status",
        action="store_true",
        help="Generate compact evidence-bounded parent feedback using optional 家长摘要 entries.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
    result = run_feedback_workflow(
        raw_score_path=args.raw_score_path,
        lecture_config_path=args.lecture_config_path,
        feedback_output_path=args.feedback_output_path,
        template_path=args.template_path,
        payload_path=args.payload_path,
        created_config_path=args.created_config_path,
        score_sheet=sheet,
        student_overrides_path=args.student_overrides_path,
        personalized_only=args.personalized_only,
        parent_status=args.parent_status,
        student_feedback_path=args.student_feedback_path,
    )
    if result["config_path"] is not None:
        print(result["config_path"])
    print(result["feedback_output_path"])
    if result["feedback_text_output_path"] is not None:
        print(result["feedback_text_output_path"])
