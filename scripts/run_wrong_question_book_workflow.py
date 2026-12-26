from __future__ import annotations

import argparse
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import fitz
import openpyxl


TXT_SUMMARY_NAME = "summary.xlsx"
TXT_OUTPUT_DIR = "wrong_question_books"
TXT_REPORT = "report.txt"
COVER_DPI = 200
COVER_JPEG_QUALITY = 90
NAME_FONT = "china-s"
NAME_FONT_SIZE = 20
NAME_COLOR = (0.45, 0.45, 0.45)
NAME_X_RATIO = 0.397
NAME_Y_RATIO = 0.404


def normalize_text(value) -> str:
    return "" if value is None else str(value).strip()


def parse_question_numbers(value) -> list[int]:
    text = normalize_text(value)
    if not text or text in {"0", "\u5168\u5bf9"}:
        return []
    text = (
        text.replace("\uff1b", ";")
        .replace("\uff0c", ",")
        .replace("\u3001", ",")
    )
    nums = re.findall(r"\d+", text)
    result: list[int] = []
    seen: set[int] = set()
    for token in nums:
        number = int(token)
        if number == 0:
            continue
        if number not in seen:
            seen.add(number)
            result.append(number)
    return result


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\\\|?*]', "_", name).strip()
    return cleaned or "student"


def parse_lecture_range(value: str | None) -> tuple[int, int] | None:
    if value is None:
        return None
    text = value.strip()
    match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", text)
    if not match:
        raise ValueError(f"Invalid lecture range: {value}")
    start = int(match.group(1))
    end = int(match.group(2))
    if start > end:
        raise ValueError(f"Invalid lecture range: {value}")
    return start, end


@dataclass
class LectureSourceMap:
    test_start: int
    homework_start: int


@dataclass(frozen=True)
class CoverBackground:
    width: float
    height: float
    image: bytes


def parse_lecture_map(path: Path) -> dict[int, LectureSourceMap]:
    result: dict[int, LectureSourceMap] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if "," in line:
            parts = [part.strip() for part in line.split(",")]
            if len(parts) >= 3 and parts[0].isdigit():
                lecture_no = int(parts[0])
                result[lecture_no] = LectureSourceMap(int(parts[1]), int(parts[2]))
                continue

        match = re.match(
            r"\s*\u7b2c?\s*(\d+)\s*\u8bb2?\s*\u6d4b\u8bd5\s*=\s*(\d+)\s+\u4f5c\u4e1a\s*=\s*(\d+)\s*",
            line,
        )
        if match:
            lecture_no = int(match.group(1))
            result[lecture_no] = LectureSourceMap(int(match.group(2)), int(match.group(3)))
            continue

    if not result:
        raise ValueError(f"Could not parse any lecture mappings from {path}")
    return result


def find_column_specs(headers: list[str]) -> list[tuple[int, int, str]]:
    specs: list[tuple[int, int, str]] = []
    pattern = re.compile(r"^\u7b2c(\d+)\u8bb2(\u6d4b\u8bd5|\u4f5c\u4e1a)$")
    for col_idx, header in enumerate(headers[1:], start=2):
        match = pattern.match(header)
        if match:
            lecture_no = int(match.group(1))
            source_type = "test" if match.group(2) == "\u6d4b\u8bd5" else "homework"
            specs.append((col_idx, lecture_no, source_type))
    return specs


def load_summary_rows(summary_path: Path) -> list[tuple[str, dict[tuple[int, str], list[int]]]]:
    wb = openpyxl.load_workbook(summary_path, data_only=True)
    ws = wb[wb.sheetnames[0]]
    headers = [normalize_text(ws.cell(row=1, column=col).value) for col in range(1, ws.max_column + 1)]
    specs = find_column_specs(headers)

    rows: list[tuple[str, dict[tuple[int, str], list[int]]]] = []
    for row_idx in range(2, ws.max_row + 1):
        student = normalize_text(ws.cell(row=row_idx, column=1).value)
        if not student:
            continue
        record: dict[tuple[int, str], list[int]] = {}
        for col_idx, lecture_no, source_type in specs:
            q_numbers = parse_question_numbers(ws.cell(row=row_idx, column=col_idx).value)
            if q_numbers:
                record[(lecture_no, source_type)] = q_numbers
        rows.append((student, record))
    return rows


def auto_resolve_first_pdf(folder: Path, preferred_names: list[str]) -> Path | None:
    for name in preferred_names:
        candidate = folder / name
        if candidate.exists():
            return candidate
    pdfs = sorted(folder.glob("*.pdf"))
    return pdfs[0] if pdfs else None


def render_cover_backgrounds(cover_pdf: Path) -> list[CoverBackground]:
    cover_doc = fitz.open(str(cover_pdf))
    try:
        if cover_doc.page_count == 0:
            raise ValueError(f"Cover PDF has no pages: {cover_pdf}")
        scale = COVER_DPI / 72
        backgrounds: list[CoverBackground] = []
        for page in cover_doc:
            pixmap = page.get_pixmap(
                matrix=fitz.Matrix(scale, scale),
                colorspace=fitz.csRGB,
                alpha=False,
            )
            backgrounds.append(
                CoverBackground(
                    width=page.rect.width,
                    height=page.rect.height,
                    image=pixmap.tobytes("jpeg", jpg_quality=COVER_JPEG_QUALITY),
                )
            )
        return backgrounds
    finally:
        cover_doc.close()


def add_lightweight_cover(
    doc: fitz.Document,
    backgrounds: list[CoverBackground],
    student_name: str,
) -> None:
    for background in backgrounds:
        page = doc.new_page(width=background.width, height=background.height)
        page.insert_image(page.rect, stream=background.image, keep_proportion=False)

    page = doc[0]
    page.insert_text(
        (page.rect.width * NAME_X_RATIO, page.rect.height * NAME_Y_RATIO),
        student_name,
        fontsize=NAME_FONT_SIZE,
        fontname=NAME_FONT,
        color=NAME_COLOR,
    )


def append_source_page(
    target: fitz.Document,
    source: fitz.Document,
    page_no_1_based: int,
    label: str,
    *,
    final: bool,
) -> None:
    page_index = page_no_1_based - 1
    if page_index < 0 or page_index >= source.page_count:
        raise IndexError(f"Source page {page_no_1_based} out of range for {label}")
    target.insert_pdf(source, from_page=page_index, to_page=page_index, final=final)


def zip_output_folder(output_dir: Path, zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in sorted(output_dir.iterdir(), key=lambda p: p.name):
            if item.is_file() and item.name != zip_path.name:
                zf.write(item, arcname=item.name)
    return zip_path


def run_wrong_question_book_workflow(
    class_dir: str,
    summary_path: str | None = None,
    test_pdf_path: str | None = None,
    homework_pdf_path: str | None = None,
    cover_pdf_path: str | None = None,
    lecture_map_path: str | None = None,
    output_dir: str | None = None,
    lecture_range: str | None = None,
) -> dict:
    class_path = Path(class_dir)
    class_type_root = class_path.parent.parent
    question_sources_dir = class_type_root / "materials" / "question_sources"

    summary = Path(summary_path) if summary_path else class_path / "wrong_question_summary" / TXT_SUMMARY_NAME
    lecture_map = Path(lecture_map_path) if lecture_map_path else question_sources_dir / "lecture_map.txt"
    test_pdf = Path(test_pdf_path) if test_pdf_path else auto_resolve_first_pdf(question_sources_dir, ["test_source.pdf", "test.pdf", "test_questions.pdf"])
    homework_pdf = Path(homework_pdf_path) if homework_pdf_path else auto_resolve_first_pdf(question_sources_dir, ["homework_source.pdf", "homework.pdf", "homework_questions.pdf"])
    cover_pdf = Path(cover_pdf_path) if cover_pdf_path else auto_resolve_first_pdf(class_path / "cover", ["cover.pdf"])
    out_dir = Path(output_dir) if output_dir else class_path / "wrong_question_summary" / TXT_OUTPUT_DIR

    if not summary.exists():
        raise FileNotFoundError(f"Summary workbook not found: {summary}")
    if not lecture_map.exists():
        raise FileNotFoundError(f"Lecture map file not found: {lecture_map}")
    if test_pdf is None or not test_pdf.exists():
        raise FileNotFoundError("Test-source PDF not found.")
    if cover_pdf is None or not cover_pdf.exists():
        raise FileNotFoundError("Cover PDF not found.")

    mapping = parse_lecture_map(lecture_map)
    rows = load_summary_rows(summary)
    lecture_window = parse_lecture_range(lecture_range)
    out_dir.mkdir(parents=True, exist_ok=True)

    cover_backgrounds = render_cover_backgrounds(cover_pdf)
    test_doc = fitz.open(str(test_pdf))
    homework_doc = fitz.open(str(homework_pdf)) if homework_pdf and homework_pdf.exists() else None

    success = 0
    skipped = 0
    failed = 0
    total_pdf_bytes = 0
    max_pdf_bytes = 0
    details: list[str] = []

    for student, record in rows:
        if lecture_window is not None:
            start_lecture, end_lecture = lecture_window
            record = {
                key: value
                for key, value in record.items()
                if start_lecture <= key[0] <= end_lecture
            }
        if not record:
            skipped += 1
            details.append(f"SKIP {student}: no wrong-question data")
            continue

        target = fitz.open()
        add_lightweight_cover(target, cover_backgrounds, student)

        try:
            pages_to_append: list[tuple[fitz.Document, int, str]] = []
            for (lecture_no, source_type), q_numbers in sorted(record.items(), key=lambda item: (item[0][0], item[0][1])):
                source_map = mapping.get(lecture_no)
                if source_map is None:
                    raise KeyError(f"Missing lecture map for lecture {lecture_no}")

                if source_type == "test":
                    start_page = source_map.test_start
                    source_doc = test_doc
                    source_name = "\u6d4b\u8bd5"
                else:
                    start_page = source_map.homework_start
                    source_doc = homework_doc
                    source_name = "\u4f5c\u4e1a"

                if start_page <= 0 or source_doc is None:
                    details.append(f"SKIP_PAGE {student}: lecture {lecture_no} {source_name} has no configured source PDF/page")
                    continue

                for q_no in q_numbers:
                    page_no = start_page + q_no - 1
                    label = f"\u9898\u76ee\u6765\u6e90\uff1a\u7b2c{lecture_no}\u8bb2{source_name}\u7b2c{q_no}\u9898\uff08\u7b2c{page_no}\u9875\uff09"
                    pages_to_append.append((source_doc, page_no, label))

            last_insert_by_source = {
                id(source_doc): index
                for index, (source_doc, _, _) in enumerate(pages_to_append)
            }
            # Keep PyMuPDF's resource map until the final page from each source PDF.
            for index, (source_doc, page_no, label) in enumerate(pages_to_append):
                append_source_page(
                    target,
                    source_doc,
                    page_no,
                    label,
                    final=index == last_insert_by_source[id(source_doc)],
                )

            if target.page_count <= len(cover_backgrounds):
                skipped += 1
                details.append(f"SKIP {student}: no valid source pages after filtering")
                continue

            target.subset_fonts()
            pdf_name = f"{sanitize_filename(student)}_\u9519\u9898\u96c6.pdf"
            pdf_path = out_dir / pdf_name
            target.save(str(pdf_path), garbage=4, deflate=True)
            pdf_bytes = pdf_path.stat().st_size
            total_pdf_bytes += pdf_bytes
            max_pdf_bytes = max(max_pdf_bytes, pdf_bytes)
            success += 1
            details.append(f"OK {student}: {pdf_name}")
        except Exception as exc:
            failed += 1
            details.append(f"FAIL {student}: {exc}")
        finally:
            target.close()

    report_text = (
        f"\u6210\u529f={success} \u8df3\u8fc7={skipped} \u5931\u8d25={failed}\n"
        f"PDF total bytes={total_pdf_bytes}; largest PDF bytes={max_pdf_bytes}; font subsetting=enabled\n\n"
        + "\n".join(details) + "\n"
    )
    report_path = out_dir / TXT_REPORT
    report_path.write_text(report_text, encoding="utf-8")

    zip_path = out_dir.parent / f"{class_path.name}_wrong_question_books.zip"
    zip_output_folder(out_dir, zip_path)

    test_doc.close()
    if homework_doc is not None:
        homework_doc.close()

    return {
        "output_dir": str(out_dir),
        "zip_path": str(zip_path),
        "report_path": str(report_path),
        "success": success,
        "skipped": skipped,
        "failed": failed,
        "total_pdf_bytes": total_pdf_bytes,
        "max_pdf_bytes": max_pdf_bytes,
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Generate per-student wrong-question book PDFs from one class summary workbook.")
    parser.add_argument("class_dir", help="Path to a class directory such as <workspace_root>/phy1/classes/Longwan.")
    parser.add_argument("--summary", dest="summary_path", help="Optional summary workbook path.")
    parser.add_argument("--test-pdf", dest="test_pdf_path", help="Optional test-source PDF path.")
    parser.add_argument("--homework-pdf", dest="homework_pdf_path", help="Optional homework-source PDF path.")
    parser.add_argument("--cover-pdf", dest="cover_pdf_path", help="Optional cover PDF path.")
    parser.add_argument("--lecture-map", dest="lecture_map_path", help="Optional lecture_map.txt path.")
    parser.add_argument("--output-dir", dest="output_dir", help="Optional output directory.")
    parser.add_argument("--lecture-range", dest="lecture_range", help="Optional lecture range like 1-5.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_wrong_question_book_workflow(
        class_dir=args.class_dir,
        summary_path=args.summary_path,
        test_pdf_path=args.test_pdf_path,
        homework_pdf_path=args.homework_pdf_path,
        cover_pdf_path=args.cover_pdf_path,
        lecture_map_path=args.lecture_map_path,
        output_dir=args.output_dir,
        lecture_range=args.lecture_range,
    )
    print(result["zip_path"])
