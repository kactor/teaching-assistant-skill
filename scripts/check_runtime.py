from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import platform
import sys
import tempfile
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parent.parent
REQUIREMENTS_PATH = SKILL_DIR / "requirements.txt"
MODULE_BY_DISTRIBUTION = {
    "openpyxl": "openpyxl",
    "pandas": "pandas",
    "PyMuPDF": "fitz",
    "pypdf": "pypdf",
    "PyYAML": "yaml",
}


def load_expected_versions() -> dict[str, str]:
    expected: dict[str, str] = {}
    for raw_line in REQUIREMENTS_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, version = line.partition("==")
        if not separator or not name or not version:
            raise ValueError(f"Requirement must be pinned with ==: {line}")
        expected[name] = version
    return expected


def run_file_smoke_tests() -> None:
    import fitz
    import openpyxl
    import pandas as pd
    import pypdf

    with tempfile.TemporaryDirectory(prefix="shit-runtime-") as temp_dir:
        root = Path(temp_dir)

        workbook_path = root / "openpyxl.xlsx"
        workbook = openpyxl.Workbook()
        workbook.active["A1"] = "ok"
        workbook.save(workbook_path)
        assert openpyxl.load_workbook(workbook_path, data_only=True).active["A1"].value == "ok"

        pandas_path = root / "pandas.xlsx"
        pd.DataFrame({"value": [1, 2]}).to_excel(pandas_path, index=False)
        assert pd.read_excel(pandas_path)["value"].tolist() == [1, 2]

        pypdf_path = root / "pypdf.pdf"
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=72, height=72)
        with pypdf_path.open("wb") as handle:
            writer.write(handle)
        assert len(pypdf.PdfReader(pypdf_path).pages) == 1

        pymupdf_path = root / "pymupdf.pdf"
        document = fitz.open()
        page = document.new_page(width=72, height=72)
        page.insert_text((10, 20), "ok")
        document.save(pymupdf_path)
        document.close()
        with fitz.open(pymupdf_path) as rendered:
            assert rendered.page_count == 1


def check_runtime(quick: bool = False) -> dict:
    errors: list[str] = []
    if sys.version_info < (3, 11):
        errors.append(f"Python 3.11+ is required, found {platform.python_version()}.")

    expected = load_expected_versions()
    installed: dict[str, str] = {}
    try:
        importlib.import_module("pip")
        installed["pip"] = importlib.metadata.version("pip")
    except Exception as exc:
        errors.append(f"pip import failed: {exc}")

    for distribution, module_name in MODULE_BY_DISTRIBUTION.items():
        try:
            importlib.import_module(module_name)
            installed[distribution] = importlib.metadata.version(distribution)
        except Exception as exc:
            errors.append(f"{distribution} import failed: {exc}")
            continue
        if installed[distribution] != expected.get(distribution):
            errors.append(
                f"{distribution} version mismatch: expected {expected.get(distribution)}, "
                f"found {installed[distribution]}."
            )

    if not quick and not errors:
        try:
            run_file_smoke_tests()
        except Exception as exc:
            errors.append(f"File smoke test failed: {exc}")

    result = {
        "ok": not errors,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": installed,
        "errors": errors,
    }
    if errors:
        raise RuntimeError("; ".join(errors))
    return result


def parse_args():
    parser = argparse.ArgumentParser(description="Validate the skill-owned Linux Python runtime.")
    parser.add_argument("--quick", action="store_true", help="Check versions and imports only.")
    parser.add_argument("--quiet", action="store_true", help="Suppress JSON output on success.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        result = check_runtime(quick=args.quick)
    except Exception as exc:
        print(f"Runtime validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
    if not args.quiet:
        print(json.dumps(result, ensure_ascii=False, indent=2))
