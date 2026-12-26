from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent


def load_module(module_name: str, file_name: str):
    path = SCRIPT_DIR / file_name
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


summary_mod = load_module("wrong_question_summary_mod", "run_wrong_question_summary_workflow.py")
book_mod = load_module("wrong_question_book_mod", "run_wrong_question_book_workflow.py")


def run_wrong_question_collection_workflow(class_type_root: str, lecture_range: str | None = None) -> dict:
    root = Path(class_type_root)
    classes_dir = root / "classes"
    if not classes_dir.exists():
        raise FileNotFoundError(f"Classes directory not found: {classes_dir}")

    summary_result = summary_mod.run_wrong_question_summary_workflow_with_options(
        class_type_root,
        dedupe=True,
    )

    generated_books: list[str] = []
    for class_dir in sorted([path for path in classes_dir.iterdir() if path.is_dir()], key=lambda p: p.name.lower()):
        summary_path = class_dir / "wrong_question_summary" / "summary.xlsx"
        if not summary_path.exists():
            continue
        result = book_mod.run_wrong_question_book_workflow(str(class_dir), lecture_range=lecture_range)
        generated_books.append(result["zip_path"])

    return {
        "summary_files": summary_result["deduped"] or summary_result["built"],
        "book_archives": generated_books,
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Run the end-to-end wrong-question collection workflow for one class type.")
    parser.add_argument("class_type_root", help="Path to a class-type root such as <workspace_root>/phy1.")
    parser.add_argument(
        "--lecture-range",
        dest="lecture_range",
        help="Optional PDF lecture range like 1-5. The summary remains complete.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_wrong_question_collection_workflow(args.class_type_root, lecture_range=args.lecture_range)
    for item in result["summary_files"]:
        print(item)
    for item in result["book_archives"]:
        print(item)
