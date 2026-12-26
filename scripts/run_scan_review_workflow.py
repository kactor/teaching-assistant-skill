from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import fitz


def normalize_name(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_page_range(value) -> tuple[int, int] | None:
    text = normalize_name(value)
    if not text:
        return None
    text = text.replace("－", "-").replace("—", "-").replace("–", "-")
    match = re.search(r"(\d+)\s*(?:-|~|到|至)\s*(\d+)", text)
    if match:
        start, end = int(match.group(1)), int(match.group(2))
        return (start, end) if start <= end else (end, start)
    match = re.search(r"\b(\d+)\b", text)
    if match:
        page = int(match.group(1))
        return page, page
    return None


def discover_score_workbook(root: Path) -> Path | None:
    candidates = sorted(root.rglob("*.xlsx"))
    preferred = [
        path
        for path in candidates
        if "raw_scores" in path.name.lower() or "成绩" in path.name
    ]
    return (preferred or candidates or [None])[0]


def discover_scan_pdfs(root: Path) -> list[Path]:
    explicit_dir = root / "scan_inputs"
    search_root = explicit_dir if explicit_dir.exists() else root
    excluded = ("解析", "analysis", "讲义", "pretest", "课前测", "config")
    result = []
    for path in sorted(search_root.rglob("*.pdf")):
        if any(token in path.name.lower() for token in excluded):
            continue
        result.append(path)
    return result


def discover_source_test_pdf(root: Path) -> Path | None:
    candidates = sorted(root.rglob("*.pdf"))
    preferred = [
        path
        for path in candidates
        if "scan_inputs" not in path.parts
        and "课前测" in path.name
        and "解析" not in path.name
    ]
    return (preferred or [None])[0]


def load_roster(score_workbook: Path | None) -> list[str]:
    if score_workbook is None:
        return []
    try:
        import openpyxl

        workbook = openpyxl.load_workbook(score_workbook, read_only=True, data_only=True)
    except Exception:
        return []

    names: list[str] = []
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        for row in rows[:12]:
            headers = [normalize_name(value) for value in row]
            name_columns = [
                index
                for index, value in enumerate(headers)
                if value in {"姓名", "学生姓名"}
            ]
            if not name_columns:
                continue
            name_col = name_columns[0]
            score_col = next(
                (
                    index
                    for index, value in enumerate(headers)
                    if "总分" in value or "得分" in value
                ),
                None,
            )
            for data_row in rows[rows.index(row) + 1 :]:
                if name_col >= len(data_row):
                    continue
                # The roster is needed before scores are entered. Keep every
                # non-empty student name so fixed page blocks can be divided
                # for a fresh lecture as well as a completed score sheet.
                name = normalize_name(data_row[name_col])
                if name and name not in names and name not in {"辅助行"}:
                    names.append(name)
            if names:
                return names
    return names


def parse_pages_per_student(value) -> int | None:
    text = normalize_name(value)
    if not text:
        return None
    match = re.fullmatch(r"\d+", text)
    if not match:
        return None
    pages = int(text)
    return pages if pages > 0 else None


def load_pages_per_student(score_workbook: Path | None) -> int | None:
    """Read one global pages-per-student setting from the raw workbook.

    The preferred layout places the label `每人页数` in a metadata column and
    the integer in the cell directly below it. A right-adjacent integer is also
    accepted so older hand-edited sheets remain usable.
    """
    if score_workbook is None:
        return None
    try:
        import openpyxl

        workbook = openpyxl.load_workbook(score_workbook, read_only=True, data_only=True)
    except Exception:
        return None

    labels = {"每人页数", "每人扫描页数", "扫描页数/人", "扫描每人页数"}
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        for row_index, row in enumerate(rows[:15]):
            for col_index, value in enumerate(row):
                if normalize_name(value) not in labels:
                    continue
                candidates = []
                if row_index + 1 < len(rows):
                    next_row = rows[row_index + 1]
                    if col_index < len(next_row):
                        candidates.append(next_row[col_index])
                if col_index + 1 < len(row):
                    candidates.append(row[col_index + 1])
                if row_index + 2 < len(rows):
                    next_next_row = rows[row_index + 2]
                    if col_index < len(next_next_row):
                        candidates.append(next_next_row[col_index])
                for candidate in candidates:
                    pages = parse_pages_per_student(candidate)
                    if pages is not None:
                        return pages
    return None


def load_explicit_scan_map(score_workbook: Path | None) -> list[dict]:
    if score_workbook is None:
        return []
    try:
        import openpyxl

        workbook = openpyxl.load_workbook(score_workbook, read_only=True, data_only=True)
    except Exception:
        return []

    mappings: list[dict] = []
    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))
        header_rows = rows[:15]
        name_col = scan_file_col = scan_page_col = None
        header_row_indexes: list[int] = []
        for row_index, row in enumerate(header_rows):
            headers = [normalize_name(value) for value in row]
            for index, value in enumerate(headers):
                if value in {"姓名", "学生姓名"}:
                    name_col = index
                    header_row_indexes.append(row_index)
                elif value == "扫描文件":
                    scan_file_col = index
                    header_row_indexes.append(row_index)
                elif value in {"扫描页码", "扫描页范围"}:
                    scan_page_col = index
                    header_row_indexes.append(row_index)
        if name_col is None or scan_page_col is None:
            continue
        data_start = max(header_row_indexes, default=0) + 1
        for row in rows[data_start:]:
            if name_col >= len(row) or scan_page_col >= len(row):
                continue
            student = normalize_name(row[name_col])
            page_range = parse_page_range(row[scan_page_col])
            if not student or not page_range or student == "辅助行":
                continue
            scan_file = ""
            if scan_file_col is not None and scan_file_col < len(row):
                scan_file = normalize_name(row[scan_file_col])
            mappings.append(
                {
                    "student": student,
                    "scan_file": scan_file,
                    "start_page": page_range[0],
                    "end_page": page_range[1],
                    "sheet": sheet.title,
                }
            )
        if mappings:
            return mappings
    return mappings


def build_explicit_ranges(
    mappings: list[dict],
    scan_records: list[dict],
) -> tuple[list[dict], list[dict]]:
    by_name = {record["pdf"]: record for record in scan_records}
    by_basename = {Path(record["pdf"]).name: record for record in scan_records}
    ranges: list[dict] = []
    ambiguous: list[dict] = []
    for mapping in mappings:
        record = None
        if mapping["scan_file"]:
            record = by_basename.get(Path(mapping["scan_file"]).name)
        elif len(scan_records) == 1:
            record = scan_records[0]
        if record is None:
            ambiguous.append(
                {
                    "student": mapping["student"],
                    "reason": "扫描文件 did not match a discovered scan PDF",
                    "scan_file": mapping["scan_file"],
                }
            )
            continue
        if mapping["end_page"] > record["page_count"]:
            ambiguous.append(
                {
                    "student": mapping["student"],
                    "reason": "扫描页码 exceeds the PDF page count",
                    "pdf": record["pdf"],
                    "start_page": mapping["start_page"],
                    "end_page": mapping["end_page"],
                }
            )
            continue
        ranges.append(
            {
                "student": mapping["student"],
                "pdf": record["pdf"],
                "start_page": mapping["start_page"],
                "end_page": mapping["end_page"],
                "evidence_confidence": "high",
                "evidence": ["raw_workbook_scan_page_map", f"sheet:{mapping['sheet']}"],
            }
        )
    pdf_order = {record["pdf"]: index for index, record in enumerate(scan_records)}
    ranges.sort(key=lambda item: (pdf_order.get(item["pdf"], 10**9), item["start_page"]))
    return ranges, ambiguous



def ranges_cover_all_pages(scan_records: list[dict], ranges: list[dict]) -> bool:
    for record in scan_records:
        covered = [False] * (record["page_count"] + 1)
        for item in ranges:
            if item["pdf"] != record["pdf"]:
                continue
            for page in range(max(1, item["start_page"]), min(record["page_count"], item["end_page"]) + 1):
                covered[page] = True
        if not all(covered[1:]):
            return False
    return True


def merge_explicit_with_fixed_ranges(
    global_ranges: list[dict],
    explicit_ranges: list[dict],
    scan_records: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Overlay row-level ranges on fixed blocks while retaining uncovered pages."""
    merged = list(global_ranges)
    ambiguous: list[dict] = []
    for explicit in explicit_ranges:
        overlaps = [
            item for item in merged
            if item["pdf"] == explicit["pdf"]
            and item["start_page"] <= explicit["end_page"]
            and explicit["start_page"] <= item["end_page"]
        ]
        merged = [item for item in merged if item not in overlaps]
        merged.append(explicit)

    for record in scan_records:
        pdf = record["pdf"]
        page_count = record["page_count"]
        covered = [False] * (page_count + 1)
        for item in merged:
            if item["pdf"] != pdf:
                continue
            for page in range(max(1, item["start_page"]), min(page_count, item["end_page"]) + 1):
                covered[page] = True
        page = 1
        while page <= page_count:
            if covered[page]:
                page += 1
                continue
            start = page
            while page <= page_count and not covered[page]:
                page += 1
            merged.append(
                {
                    "student": None,
                    "candidate_students": [],
                    "pdf": pdf,
                    "start_page": start,
                    "end_page": page - 1,
                    "evidence_confidence": "low",
                    "evidence": ["fixed_page_blocks_with_explicit_override"],
                }
            )

    order = {record["pdf"]: index for index, record in enumerate(scan_records)}
    merged.sort(key=lambda item: (order.get(item["pdf"], 10**9), item["start_page"]))
    return merged, ambiguous

def render_contact_sheet(pdf_path: Path, output_dir: Path) -> dict:
    doc = fitz.open(pdf_path)
    try:
        thumb_dir = output_dir / "page_thumbnails" / pdf_path.stem
        thumb_dir.mkdir(parents=True, exist_ok=True)
        thumbnails: list[Path] = []
        scale = 110 / 72
        for page_number, page in enumerate(doc, start=1):
            pixmap = page.get_pixmap(
                matrix=fitz.Matrix(scale, scale),
                colorspace=fitz.csRGB,
                alpha=False,
            )
            thumb_path = thumb_dir / f"p{page_number:04d}.jpg"
            thumb_path.write_bytes(pixmap.tobytes("jpeg", jpg_quality=82))
            thumbnails.append(thumb_path)

        columns = 5
        contact_base = output_dir / "contact_sheets" / f"{pdf_path.stem}_contact"
        contact_base.parent.mkdir(parents=True, exist_ok=True)
        contact_doc = fitz.open()
        cell_width, cell_height = 230, 340
        page_capacity = columns * 2
        for batch_start in range(0, len(thumbnails), page_capacity):
            batch = thumbnails[batch_start : batch_start + page_capacity]
            contact_page = contact_doc.new_page(
                width=columns * cell_width,
                height=2 * cell_height,
            )
            for offset, thumb_path in enumerate(batch):
                x = (offset % columns) * cell_width + 5
                y = (offset // columns) * cell_height + 22
                contact_page.insert_text((x, y - 6), f"p{batch_start + offset + 1}", fontsize=9)
                contact_page.insert_image(
                    fitz.Rect(x, y, x + cell_width - 10, y + cell_height - 30),
                    filename=str(thumb_path),
                )
        contact_pdf = contact_base.with_suffix(".pdf")
        contact_doc.save(contact_pdf)
        contact_doc.close()
        return {
            "pdf": str(pdf_path),
            "page_count": len(thumbnails),
            "contact_sheet": str(contact_pdf),
            "page_thumbnails": [str(path) for path in thumbnails],
        }
    finally:
        doc.close()


def infer_fixed_page_count(total_pages: int, student_count: int) -> int | None:
    if student_count <= 0 or total_pages % student_count:
        return None
    pages = total_pages // student_count
    return pages if 1 <= pages <= 8 else None


def source_page_count(path: Path | None) -> int | None:
    if path is None:
        return None
    doc = fitz.open(path)
    try:
        return doc.page_count
    finally:
        doc.close()


def build_page_ranges(
    scan_records: list[dict],
    roster: list[str],
    pages_per_student: int | None,
    source_pages: int | None = None,
) -> tuple[list[dict], list[dict]]:
    total_pages = sum(record["page_count"] for record in scan_records)
    inferred = pages_per_student or source_pages or infer_fixed_page_count(total_pages, len(roster))
    if inferred is None or total_pages % inferred:
        ambiguous = []
        for record in scan_records:
            for page_number in range(1, record["page_count"] + 1):
                ambiguous.append(
                    {
                        "pdf": record["pdf"],
                        "page": page_number,
                        "reason": "No reliable fixed page count or roster alignment",
                    }
                )
        return [], ambiguous
    if any(record["page_count"] % inferred for record in scan_records):
        return [], [
            {
                "reason": "A source PDF ends inside a student block",
                "pdf": record["pdf"],
                "page_count": record["page_count"],
                "pages_per_student": inferred,
            }
            for record in scan_records
            if record["page_count"] % inferred
        ]

    block_count = total_pages // inferred
    if not roster or len(roster) < block_count:
        return [], [
            {
                "reason": "The scan contains more student blocks than the available roster",
                "block_count": block_count,
                "roster_count": len(roster),
            }
        ]

    if len(roster) > block_count:
        ranges: list[dict] = []
        block_index = 0
        for record in scan_records:
            for start_page in range(1, record["page_count"] + 1, inferred):
                block_index += 1
                ranges.append(
                    {
                        "student": None,
                        "candidate_students": roster,
                        "block_index": block_index,
                        "pdf": record["pdf"],
                        "start_page": start_page,
                        "end_page": start_page + inferred - 1,
                        "evidence_confidence": "low",
                        "evidence": ["source_test_page_count"],
                    }
                )
        return ranges, [
            {
                "reason": "Roster contains more names than scanned blocks. Match names from page headers.",
                "block_count": block_count,
                "roster_count": len(roster),
            }
        ]

    ranges: list[dict] = []
    student_index = 0
    for record in scan_records:
        remaining = record["page_count"]
        start_page = 1
        while remaining > 0 and student_index < len(roster):
            take = min(inferred, remaining)
            end_page = start_page + take - 1
            ranges.append(
                {
                    "student": roster[student_index],
                    "pdf": record["pdf"],
                    "start_page": start_page,
                    "end_page": end_page,
                    "evidence_confidence": "medium",
                    "evidence": ["roster_order", f"{inferred}_page_blocks"],
                }
            )
            start_page = end_page + 1
            remaining -= take
            student_index += 1
    if student_index != len(roster) or any(
        range_record["end_page"] > next(
            item["page_count"]
            for item in scan_records
            if item["pdf"] == range_record["pdf"]
        )
        for range_record in ranges
    ):
        return [], [
            {
                "reason": "Roster and scan page counts did not align",
                "pdfs": [record["pdf"] for record in scan_records],
            }
        ]
    return ranges, []


def run_scan_review_workflow(
    intake_root: str,
    output_dir: str | None = None,
    pages_per_student: int | None = None,
    source_test_pdf: str | None = None,
    score_workbook: str | None = None,
) -> dict:
    root = Path(intake_root).resolve()
    destination = Path(output_dir).resolve() if output_dir else root / "scan_review"
    destination.mkdir(parents=True, exist_ok=True)
    score_path = Path(score_workbook).resolve() if score_workbook else None
    score_workbook = score_path if score_path and score_path.exists() else discover_score_workbook(root)
    scan_pdfs = discover_scan_pdfs(root)
    source_path = Path(source_test_pdf).resolve() if source_test_pdf else discover_source_test_pdf(root)
    if not scan_pdfs:
        raise FileNotFoundError(f"No scan PDFs found under {root}")

    scan_records = [render_contact_sheet(path, destination) for path in scan_pdfs]
    roster = load_roster(score_workbook)
    explicit_map = load_explicit_scan_map(score_workbook)
    workbook_pages_per_student = load_pages_per_student(score_workbook)
    pages_from_source = source_page_count(source_path)
    fixed_pages = pages_per_student or workbook_pages_per_student
    if explicit_map:
        explicit_ranges, ambiguous = build_explicit_ranges(explicit_map, scan_records)
        if ranges_cover_all_pages(scan_records, explicit_ranges):
            ranges = explicit_ranges
            mapping_mode = "raw_workbook_scan_page_map"
        elif fixed_pages or pages_from_source:
            global_ranges, global_ambiguous = build_page_ranges(
                scan_records,
                roster,
                fixed_pages,
                source_pages=pages_from_source,
            )
            ranges, merge_ambiguous = merge_explicit_with_fixed_ranges(
                global_ranges, explicit_ranges, scan_records
            )
            if not ranges_cover_all_pages(scan_records, ranges):
                ambiguous.extend(global_ambiguous)
            ambiguous.extend(merge_ambiguous)
            mapping_mode = "raw_workbook_pages_per_student_with_overrides"
        else:
            ranges = explicit_ranges
            mapping_mode = "raw_workbook_scan_page_map"
    else:
        ranges, ambiguous = build_page_ranges(
            scan_records,
            roster,
            fixed_pages,
            source_pages=pages_from_source,
        )
        if pages_per_student is not None:
            mapping_mode = "cli_pages_per_student"
        elif workbook_pages_per_student is not None:
            mapping_mode = "raw_workbook_pages_per_student"
        else:
            mapping_mode = "inferred"
    result = {
        "intake_root": str(root),
        "score_workbook": str(score_workbook) if score_workbook else None,
        "source_test_pdf": str(source_path) if source_path else None,
        "source_test_page_count": pages_from_source,
        "pages_per_student": pages_per_student or workbook_pages_per_student or pages_from_source,
        "pages_per_student_source": (
            "cli" if pages_per_student is not None
            else "raw_workbook" if workbook_pages_per_student is not None
            else "blank_test_pdf" if pages_from_source is not None
            else None
        ),
        "mapping_mode": mapping_mode,
        "roster": roster,
        "scan_files": scan_records,
        "page_ranges": ranges,
        "ambiguous": ambiguous,
        "next_step": "Inspect contact_sheets and review ambiguous ranges before reading handwriting.",
    }
    manifest_path = destination / "scan_index.json"
    manifest_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    result["manifest_path"] = str(manifest_path)
    return result


def parse_args():
    parser = argparse.ArgumentParser(description="Index contiguous student ranges in one or more class scan PDFs.")
    parser.add_argument("intake_root", help="Folder containing scan PDFs and an optional raw score workbook.")
    parser.add_argument("--output-dir", help="Output directory. Defaults to <intake_root>/scan_review.")
    parser.add_argument(
        "--pages-per-student",
        type=int,
        help="Optional fixed page count. When omitted, infer it from total pages and the score-workbook roster.",
    )
    parser.add_argument(
        "--source-test-pdf",
        help="Blank test PDF. Its page count becomes the fixed pages-per-student value.",
    )
    parser.add_argument(
        "--score-workbook",
        help="Raw score workbook to use for roster and explicit scan-page mapping.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_scan_review_workflow(
        args.intake_root,
        output_dir=args.output_dir,
        pages_per_student=args.pages_per_student,
        source_test_pdf=args.source_test_pdf,
        score_workbook=args.score_workbook,
    )
    print(result["manifest_path"])
    for item in result["scan_files"]:
        print(item["contact_sheet"])
