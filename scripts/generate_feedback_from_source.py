from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import pandas as pd

CN_LPAREN = "\uFF08"
CN_RPAREN = "\uFF09"
CN_COMMA = "\uFF0C"
CN_SEMI = "\uFF1B"
CN_ENUM = "\u3001"
CN_PERIOD = "\u3002"

TXT_NAME = "\u59D3\u540D"
TXT_STUDENT_NAME = "\u5B66\u751F\u59D3\u540D"
TXT_SCORE = "\u603B\u5206"
TXT_WRONG_QIDS = "\u9519\u8BEF\u9898\u53F7"
TXT_FULL_SCORE = "\u6EE1\u5206"
TXT_POINTS = "\u5206"
TXT_QNO = "\u9898\u53F7"
TXT_EXPLANATION = "\u89E3\u6790\u6587\u672C"
TXT_PARENT_SUMMARY = "\u5bb6\u957f\u6458\u8981"
TXT_FOCUS_TYPE = "重点题型"
TXT_CORE_UNDERSTANDING = "核心理解"
TXT_FEEDBACK = "\u53CD\u9988"
TXT_SCORE_SENTENCE = "\u5B69\u5B50\u672C\u6B21\u5F97\u5206\u4E3A\uFF1A{score}/{full}\u3002"
TXT_FALLBACK = "\u2705 \u7B2C{qid}\u9898\uFF1A\u672C\u9898\u5BF9\u5E94\u77E5\u8BC6\u70B9\u5EFA\u8BAE\u518D\u5DE9\u56FA\uFF0C\u6CE8\u610F\u628A\u6761\u4EF6\u8BFB\u5168\uFF0C\u6309\u6B65\u9AA4\u5217\u5F0F\uFF0C\u5E76\u68C0\u67E5\u7B26\u53F7\u4E0E\u5355\u4F4D\u3002"
TXT_HELPER_ROW = "\u8F85\u52A9\u884C"


def normalize_text(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).replace("\n", "").replace("\r", "").replace(" ", "").strip()


def normalize_question_id(value) -> str:
    s = normalize_text(value)
    if not s:
        return ""

    # Handle payload-style keys before replacing the underscore. The old order
    # turned q1_1 into q1(1 and lost the sub-question mapping.
    match = re.fullmatch(r"q(\d+)[_]([\d]+)", s, flags=re.IGNORECASE)
    if match:
        return f"{match.group(1)}({match.group(2)})"
    match = re.fullmatch(r"(\d+)[_]([\d]+)", s)
    if match:
        return f"{match.group(1)}({match.group(2)})"

    replacements = {
        CN_LPAREN: "(",
        CN_RPAREN: ")",
        CN_COMMA: ",",
        CN_SEMI: ";",
        CN_ENUM: ",",
    }
    for old, new in replacements.items():
        s = s.replace(old, new)

    match = re.fullmatch(r"q(\d+)\(([\d,]+)\)", s, flags=re.IGNORECASE)
    if match:
        return f"{match.group(1)}({match.group(2)})"
    if re.fullmatch(r"q\d+", s, flags=re.IGNORECASE):
        return s[1:]
    if re.fullmatch(r"(\d+)\.0+", s):
        return s.split(".")[0]
    return s


def format_number_for_display(value) -> str:
    try:
        num = float(value)
        if num.is_integer():
            return str(int(num))
        return str(num)
    except (ValueError, TypeError):
        return str(value).strip()


def add_score_to_intro(intro_text: str, score, full_score) -> str:
    intro_text = "" if intro_text is None else str(intro_text).strip()
    insert_text = TXT_SCORE_SENTENCE.format(
        score=format_number_for_display(score),
        full=format_number_for_display(full_score),
    )
    if not intro_text:
        return insert_text
    first_stop = intro_text.find(CN_PERIOD)
    if first_stop == -1:
        return insert_text + intro_text
    first = intro_text[: first_stop + 1]
    rest = intro_text[first_stop + 1 :].lstrip()
    return first + insert_text + rest


def split_top_level_question_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch in ";\n\r" and depth == 0:
            token = "".join(buf).strip()
            if token:
                tokens.append(token)
            buf = []
        else:
            buf.append(ch)
    token = "".join(buf).strip()
    if token:
        tokens.append(token)
    return tokens


def parse_question_token(token: str) -> list[str]:
    token = normalize_question_id(token)
    if token in {"", "0"}:
        return []

    m_whole = re.fullmatch(r"(\d+)", token)
    if m_whole:
        return [m_whole.group(1)]

    m_sub = re.fullmatch(r"(\d+)\(([\d,]+)\)", token)
    if m_sub:
        parent = m_sub.group(1)
        result: list[str] = []
        seen: set[str] = set()
        for part in m_sub.group(2).split(","):
            part = normalize_question_id(part)
            if re.fullmatch(r"\d+", part):
                qid = f"{parent}({part})"
                if qid not in seen:
                    result.append(qid)
                    seen.add(qid)
        return result

    result: list[str] = []
    seen: set[str] = set()
    for parent, sub in re.findall(r"(\d+)(?:\((\d+)\))?", token):
        qid = f"{parent}({sub})" if sub else parent
        if qid not in seen and qid != "0":
            result.append(qid)
            seen.add(qid)
    return result


def extract_question_ids(cell) -> list[str]:
    text = normalize_question_id(cell)
    if text in {"", "0"}:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for token in split_top_level_question_tokens(text):
        for qid in parse_question_token(token):
            if qid not in seen:
                result.append(qid)
                seen.add(qid)
    return result


def question_sort_key(qid: str):
    nums = [int(x) for x in re.findall(r"\d+", str(qid))]
    return tuple(nums) if nums else (10**9,)


def display_question_id(qid: str) -> str:
    return str(qid).replace("(", CN_LPAREN).replace(")", CN_RPAREN)


def extract_display_qid_from_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    m_sub = re.search(r"\u7B2C\s*(\d+)\s*\u9898\s*[\uFF08(]\s*(\d+)\s*[\uFF09)]", text)
    if m_sub:
        return f"{m_sub.group(1)}({m_sub.group(2)})"
    m_whole = re.search(r"\u7B2C\s*(\d+)\s*\u9898", text)
    if m_whole:
        return m_whole.group(1)
    return ""


def get_parent_qid(qid: str) -> str:
    qid = normalize_question_id(qid)
    if "(" in qid:
        return qid.split("(", 1)[0]
    return qid


def build_question_index(qbank: dict[str, str]):
    exact_map: dict[str, list[str]] = {}
    parent_map: dict[str, list[tuple[str, str]]] = {}
    for actual_qid, text in qbank.items():
        actual_qid = normalize_question_id(actual_qid)
        logical_qid = normalize_question_id(extract_display_qid_from_text(text) or actual_qid)
        exact_map.setdefault(logical_qid, [])
        if actual_qid not in exact_map[logical_qid]:
            exact_map[logical_qid].append(actual_qid)
        parent = get_parent_qid(logical_qid)
        parent_map.setdefault(parent, [])
        item = (logical_qid, actual_qid)
        if item not in parent_map[parent]:
            parent_map[parent].append(item)
    for parent in parent_map:
        parent_map[parent] = sorted(parent_map[parent], key=lambda item: question_sort_key(item[0]))
    return exact_map, parent_map


def compact_parent_summary(text: str) -> str:
    value = normalize_text(text)
    value = re.sub(r"^✅?\s*第\d+(?:[（(]\d+[）)])?题：?", "", value).strip()
    if not value:
        return ""
    first = re.split(r"[。！？]", value, maxsplit=1)[0].strip()
    if not first:
        return ""
    if len(first) > 80:
        first = first[:80].rstrip("，、；： ")
    return first + "。"


def resolve_requested_items(
    requested_qids: list[str],
    exact_map: dict[str, list[str]],
    parent_map: dict[str, list[tuple[str, str]]],
) -> list[dict]:
    resolved: list[dict] = []
    seen_actual: set[str] = set()
    seen_virtual: set[str] = set()

    for req in sorted(requested_qids, key=question_sort_key):
        req = normalize_question_id(req)

        if "(" in req:
            actuals = exact_map.get(req, [])
            if actuals:
                for actual in actuals:
                    if actual not in seen_actual:
                        resolved.append({"actual": actual, "display": req})
                        seen_actual.add(actual)
            elif req not in seen_virtual:
                resolved.append({"actual": None, "display": req})
                seen_virtual.add(req)
            continue

        members = parent_map.get(req, [])
        child_members = [(logical, actual) for logical, actual in members if "(" in logical]
        if child_members:
            for logical, actual in child_members:
                if actual not in seen_actual:
                    resolved.append({"actual": actual, "display": logical})
                    seen_actual.add(actual)
            continue

        actuals = exact_map.get(req, [])
        if actuals:
            for actual in actuals:
                if actual not in seen_actual:
                    resolved.append({"actual": actual, "display": req})
                    seen_actual.add(actual)
        elif req not in seen_virtual:
            resolved.append({"actual": None, "display": req})
            seen_virtual.add(req)
    return resolved


def load_config_and_bank(excel_path: str):
    cfg = pd.read_excel(excel_path, sheet_name="Sheet1")
    cfg_dict = dict(zip(cfg["key"].astype(str).str.strip(), cfg["value"].fillna("").astype(str)))

    intro_full = str(cfg_dict.get("intro_full", "")).strip()
    intro_high = str(cfg_dict.get("intro_high", "")).strip()
    intro_medium = str(cfg_dict.get("intro_medium", "")).strip()
    intro_low = str(cfg_dict.get("intro_low", "")).strip()
    parent_focus = {
        key: str(cfg_dict.get(key, "")).strip()
        for key in (
            "parent_focus",
            "parent_focus_full",
            "parent_focus_high",
            "parent_focus_medium",
            "parent_focus_low",
        )
        if str(cfg_dict.get(key, "")).strip()
    }
    if not intro_high or not intro_medium or not intro_low:
        raise ValueError("Config workbook requires intro_high / intro_medium / intro_low.")

    full_score = None
    full_score_raw = str(cfg_dict.get("full_score", "")).strip()
    if full_score_raw:
        try:
            full_score = float(full_score_raw)
        except (ValueError, TypeError):
            full_score = None

    bank = pd.read_excel(excel_path, sheet_name="Sheet2")
    bank = bank[[TXT_QNO, TXT_EXPLANATION]].dropna(subset=[TXT_QNO])
    bank[TXT_QNO] = bank[TXT_QNO].apply(normalize_question_id)
    bank[TXT_EXPLANATION] = bank[TXT_EXPLANATION].fillna("").astype(str).str.strip()
    bank = bank[(bank[TXT_QNO] != "") & (bank[TXT_EXPLANATION] != "")]
    bank = bank.drop_duplicates(subset=[TXT_QNO], keep="first")

    qbank = dict(zip(bank[TXT_QNO], bank[TXT_EXPLANATION]))
    exact_map, parent_map = build_question_index(qbank)

    raw_bank = pd.read_excel(excel_path, sheet_name="Sheet2")
    focus_bank: dict[str, str] = {}
    core_bank: dict[str, str] = {}
    if TXT_QNO in raw_bank.columns:
        for _, row in raw_bank.iterrows():
            qid = normalize_question_id(row.get(TXT_QNO))
            if not qid:
                continue
            focus = normalize_text(row.get(TXT_FOCUS_TYPE)) if TXT_FOCUS_TYPE in raw_bank.columns else ""
            core = normalize_text(row.get(TXT_CORE_UNDERSTANDING)) if TXT_CORE_UNDERSTANDING in raw_bank.columns else ""
            if focus:
                focus_bank[qid] = focus
            if core:
                core_bank[qid] = core
    parent_bank: dict[str, str] = {}
    if TXT_QNO in raw_bank.columns and TXT_PARENT_SUMMARY in raw_bank.columns:
        for _, row in raw_bank.iterrows():
            qid = normalize_question_id(row.get(TXT_QNO))
            summary = normalize_text(row.get(TXT_PARENT_SUMMARY))
            if qid and summary:
                parent_bank[qid] = summary
    if not parent_bank:
        parent_bank = {
            qid: compact_parent_summary(text)
            for qid, text in qbank.items()
            if compact_parent_summary(text)
        }
    parent_exact_map, parent_parent_map = build_question_index(parent_bank)
    return (
        intro_full,
        intro_high,
        intro_medium,
        intro_low,
        full_score,
        qbank,
        exact_map,
        parent_map,
        parent_bank,
        parent_exact_map,
        parent_parent_map,
        parent_focus,
        focus_bank,
        core_bank,
    )


def is_effectively_blank(row: pd.Series) -> bool:
    return all(normalize_text(value) == "" for value in row.tolist())


def find_header_row(raw_df: pd.DataFrame) -> int:
    for idx in range(len(raw_df)):
        row_values = [normalize_text(v) for v in raw_df.iloc[idx].tolist()]
        if TXT_SCORE in row_values and TXT_WRONG_QIDS in row_values:
            return idx
    raise ValueError("Could not find a header row containing 总分 and 错误题号.")


def find_first_matching_col(raw_df: pd.DataFrame, row_idx: int, candidates: list[str], start_col: int = 0) -> int | None:
    row_values = [normalize_text(v) for v in raw_df.iloc[row_idx].tolist()]
    wanted = [normalize_text(x) for x in candidates]
    for col_idx in range(start_col, len(row_values)):
        if row_values[col_idx] in wanted:
            return col_idx
    return None


def detect_full_score_from_raw_df(raw_df: pd.DataFrame, header_row: int) -> float | None:
    max_scan_rows = min(len(raw_df), max(header_row + 1, 5))
    for row_idx in range(max_scan_rows):
        for value in raw_df.iloc[row_idx].tolist():
            text = normalize_text(value)
            match = re.search(r"\u6EE1\u5206(\d+(?:\.\d+)?)\u5206", text)
            if match:
                return float(match.group(1))

    total = 0.0
    found = False
    for row_idx in {header_row, max(header_row - 1, 0)}:
        for value in raw_df.iloc[row_idx].tolist():
            text = normalize_text(value)
            match = re.search(r"[\uFF08(](\d+(?:\.\d+)?)\u5206[\uFF09)]", text)
            if match:
                total += float(match.group(1))
                found = True
    return total if found else None


def load_score_table(score_path: str, sheet_name=0) -> tuple[pd.DataFrame, float | None]:
    raw_df = pd.read_excel(score_path, sheet_name=sheet_name, header=None)
    header_row = find_header_row(raw_df)
    full_score = detect_full_score_from_raw_df(raw_df, header_row)

    name_col = find_first_matching_col(raw_df, max(header_row - 1, 0), [TXT_STUDENT_NAME, TXT_NAME])
    if name_col is None:
        name_col = find_first_matching_col(raw_df, header_row, [TXT_STUDENT_NAME, TXT_NAME])

    score_col = find_first_matching_col(raw_df, header_row, [TXT_SCORE])
    wrong_col = None if score_col is None else find_first_matching_col(raw_df, header_row, [TXT_WRONG_QIDS], score_col + 1)

    if name_col is None or score_col is None or wrong_col is None:
        raise ValueError("Could not auto-detect 姓名 / 总分 / 课前测错误题号 columns.")

    records: list[dict] = []
    for row_idx in range(header_row + 1, len(raw_df)):
        row = raw_df.iloc[row_idx]
        if is_effectively_blank(row):
            continue
        name = row.iloc[name_col]
        score = row.iloc[score_col]
        wrong = row.iloc[wrong_col]
        name_text = str(name).strip() if pd.notna(name) else ""
        if name_text == TXT_HELPER_ROW:
            continue
        if not name_text or pd.isna(score) or normalize_text(score) == "":
            continue
        records.append({TXT_STUDENT_NAME: name_text, TXT_SCORE: score, TXT_WRONG_QIDS: wrong})

    if not records:
        raise ValueError("Detected header row but found no valid student score records.")
    return pd.DataFrame(records), full_score


def compute_thresholds(full_score: float) -> tuple[int, int]:
    return math.floor(full_score * 0.5), math.floor(full_score * 0.8)


def get_score_level(score: float, threshold1: float, threshold2: float, full_score: float) -> str:
    if score >= full_score:
        return "full"
    if score >= threshold2:
        return "high"
    if score >= threshold1:
        return "medium"
    return "low"


def build_parent_focus_addendum(
    resolved_items: list[dict],
    focus_bank: dict[str, str] | None,
    core_bank: dict[str, str] | None,
    level: str,
) -> str:
    focus_bank = focus_bank or {}
    core_bank = core_bank or {}
    focus_types: list[str] = []
    focus_counts: dict[str, int] = {}
    focus_cores: dict[str, str] = {}
    loose_core_points: list[str] = []
    for item in resolved_items:
        qid = item.get("actual") or item.get("display")
        focus = normalize_text(focus_bank.get(qid, ""))
        core = normalize_text(core_bank.get(qid, ""))
        if focus:
            focus_counts[focus] = focus_counts.get(focus, 0) + 1
            if focus not in focus_types:
                focus_types.append(focus)
            if core and focus not in focus_cores:
                focus_cores[focus] = core.rstrip("。")
        elif core and core.rstrip("。") not in loose_core_points:
            loose_core_points.append(core.rstrip("。"))
    core_points = list(focus_cores.values()) + loose_core_points
    if level not in {"low", "medium"} and not any(count >= 2 for count in focus_counts.values()):
        return ""
    if not focus_types and not core_points:
        return ""

    method_sentences = []
    for focus, core in focus_cores.items():
        label = focus.replace("综合题", "题")
        if "功率" in focus:
            method_sentences.append(f"{label}抓住{core}。")
        else:
            method_sentences.append(f"{label}主要看{core}。")
    method_sentences.extend(f"这类题主要看{core}。" for core in loose_core_points)
    return " ".join(method_sentences)


def format_parent_question_label(qid: str) -> str:
    normalized = normalize_question_id(qid)
    if "(" in normalized and normalized.endswith(")"):
        parent, sub = normalized[:-1].split("(", 1)
        return f"第{parent}题{CN_LPAREN}{sub}{CN_RPAREN}"
    return f"第{display_question_id(normalized)}题"


def build_parent_reassurance(
    resolved_items: list[dict],
    focus_bank: dict[str, str] | None,
    level: str,
    score: float,
    full_score: float,
) -> str:
    if not resolved_items:
        if score >= full_score:
            return "这次题目全部完成，继续保持。"
        return "这次没有记录到具体错题，整体完成情况不错。"

    focus_bank = focus_bank or {}
    focus_types: list[str] = []
    for item in resolved_items:
        qid = item.get("actual") or item.get("display")
        focus = normalize_text(focus_bank.get(qid, ""))
        if focus and focus not in focus_types:
            focus_types.append(focus)
    if focus_types:
        topic_text = "、".join(focus_types)
    else:
        labels = [format_parent_question_label(item["display"]) for item in resolved_items]
        topic_text = "、".join(labels)

    part_word = "这两部分" if len(focus_types) > 1 else "这一部分"
    if level in {"full", "high"}:
        return f"这次只丢了几分，主要在{topic_text}，整体情况不错。"
    if level == "medium":
        return f"这次主要丢分在{topic_text}。先把{part_word}补起来，其他内容按课堂进度继续。"
    return f"这次分数低一些，主要卡在{topic_text}。先从{part_word}补起，一点点来。"


def compact_parent_explanations(
    resolved_items: list[dict],
    explanation_bank: dict[str, str],
    focus_bank: dict[str, str] | None,
) -> list[str]:
    """Merge repeated question-type errors into one parent-facing sentence."""
    focus_bank = focus_bank or {}
    groups: list[dict] = []
    group_by_focus: dict[str, dict] = {}
    for item in resolved_items:
        actual = item.get("actual")
        display = item.get("display")
        text = explanation_bank.get(actual, "") if actual is not None else ""
        focus = normalize_text(focus_bank.get(actual or display, ""))
        if focus and focus in group_by_focus:
            group_by_focus[focus]["items"].append(item)
            continue
        group = {"focus": focus, "items": [item], "text": text}
        groups.append(group)
        if focus:
            group_by_focus[focus] = group

    results: list[str] = []
    for group in groups:
        items = group["items"]
        if len(items) == 1 or not group["focus"]:
            item = items[0]
            display = item["display"]
            if item["actual"] is not None and item["actual"] in explanation_bank:
                results.append(explanation_bank[item["actual"]])
            else:
                results.append(f"第{display_question_id(display)}题出现了问题。")
            continue

        labels = [format_parent_question_label(item["display"]) for item in items]
        if len(labels) == 2:
            label = "和".join(labels)
        else:
            label = "、".join(labels[:-1]) + "和" + labels[-1]
        text = group["text"] or ""
        text = re.sub(r"^第\d+(?:[（(]\d+[）)])?题(?:里)?[，,：: ]*", "", text)
        results.append(label + text)
    return results


def build_feedback(
    score,
    wrong_text,
    intro_full: str,
    intro_high: str,
    intro_medium: str,
    intro_low: str,
    threshold1: float,
    threshold2: float,
    full_score: float,
    qbank: dict[str, str],
    exact_map: dict[str, list[str]],
    parent_map: dict[str, list[tuple[str, str]]],
    *,
    parent_status: bool = False,
    student_name: str = "",
    parent_qbank: dict[str, str] | None = None,
    parent_exact_map: dict[str, list[str]] | None = None,
    parent_parent_map: dict[str, list[tuple[str, str]]] | None = None,
    parent_focus: dict[str, str] | None = None,
    focus_bank: dict[str, str] | None = None,
    core_bank: dict[str, str] | None = None,
) -> str:
    requested_qids = extract_question_ids(wrong_text)
    if parent_status:
        resolved_items = resolve_requested_items(
            requested_qids,
            parent_exact_map or exact_map,
            parent_parent_map or parent_map,
        )
        explanation_bank = parent_qbank or qbank
    else:
        resolved_items = resolve_requested_items(requested_qids, exact_map, parent_map)
        explanation_bank = qbank

    score_val = float(score)
    level = get_score_level(score_val, threshold1, threshold2, full_score)
    if parent_status:
        named_student = student_name or "孩子"
        intro = f"家长您好，{named_student}本次课前测{format_number_for_display(score_val)}/{format_number_for_display(full_score)}分。"
    elif level == "full" and intro_full:
        intro = intro_full
    elif level in {"full", "high"}:
        intro = intro_high
    elif level == "medium":
        intro = intro_medium
    else:
        intro = intro_low
    if not parent_status:
        intro = add_score_to_intro(intro, score_val, full_score)

    reassurance = ""
    if parent_status:
        reassurance = build_parent_reassurance(
            resolved_items, focus_bank, level, score_val, full_score
        )

    if parent_status:
        explanations = compact_parent_explanations(
            resolved_items, explanation_bank, focus_bank
        )
    else:
        explanations: list[str] = []
        for item in resolved_items:
            actual = item["actual"]
            display = item["display"]
            if actual is not None and actual in explanation_bank:
                explanations.append(explanation_bank[actual])
            else:
                explanations.append(TXT_FALLBACK.format(qid=display_question_id(display)))
    feedback = intro
    if reassurance:
        feedback += "\n\n" + reassurance
    if explanations:
        feedback += "\n\n" + "\n".join(explanations)
    if parent_status:
        focus_addendum = build_parent_focus_addendum(
            resolved_items, focus_bank, core_bank, level
        )
        if focus_addendum:
            feedback += "\n\n" + focus_addendum
        elif parent_focus:
            focus_text = (
                parent_focus.get(f"parent_focus_{level}")
                or parent_focus.get("parent_focus")
            )
            if focus_text:
                feedback += "\n\n" + focus_text
    return feedback


def load_student_overrides(score_path: str, overrides_path: str | None = None) -> dict:
    raw_path = Path(score_path)
    path = Path(overrides_path) if overrides_path else raw_path.with_name(
        raw_path.stem.removesuffix("_raw_scores") + "_student_overrides.json"
    )
    if not path.exists():
        if overrides_path:
            raise FileNotFoundError(f"Student overrides file not found: {path}")
        return {}
    overrides = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(overrides, dict):
        raise ValueError("Student overrides must map student names to objects.")
    cleaned = {}
    for name, entry in overrides.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(entry, dict):
            raise ValueError("Each student override requires a non-empty name and an object.")
        if set(entry) - {"intro", "question_explanations"}:
            raise ValueError(f"Unsupported override fields for {name}.")
        if "intro" in entry and (not isinstance(entry["intro"], str) or not entry["intro"].strip()):
            raise ValueError(f"Student intro must be non-empty text: {name}.")
        explanations = entry.get("question_explanations", {})
        if not isinstance(explanations, dict) or any(
            not isinstance(text, str) or not text.strip() for text in explanations.values()
        ):
            raise ValueError(f"Question explanations must map question IDs to non-empty text: {name}.")
        clean_name = name.strip()
        if clean_name in cleaned:
            raise ValueError(f"Duplicate student override: {clean_name}.")
        cleaned[clean_name] = {
            **entry,
            "question_explanations": {
                normalize_question_id(key): text.strip() for key, text in explanations.items()
            },
        }
    return cleaned


def generate_feedback(
    score_path: str, bank_config_path: str | None, output_path: str, score_sheet=0,
    student_overrides_path: str | None = None,
    personalized_only: bool = False,
    parent_status: bool = False,
):
    df, detected_full_score = load_score_table(score_path, sheet_name=score_sheet)
    if personalized_only:
        intro_full = intro_high = intro_medium = intro_low = ""
        config_full_score = None
        qbank, exact_map, parent_map = {}, {}, {}
        parent_qbank, parent_exact_map, parent_parent_map, parent_focus = {}, {}, {}, {}
        focus_bank, core_bank = {}, {}
    else:
        if bank_config_path is None:
            raise ValueError("Provide a lecture config or use personalized-only mode.")
        (
            intro_full,
            intro_high,
            intro_medium,
            intro_low,
            config_full_score,
            qbank,
            exact_map,
            parent_map,
            parent_qbank,
            parent_exact_map,
            parent_parent_map,
            parent_focus,
            focus_bank,
            core_bank,
        ) = load_config_and_bank(bank_config_path)

    full_score = detected_full_score if detected_full_score is not None else config_full_score
    if full_score is None:
        raise ValueError("Could not determine full_score from raw sheet or config workbook.")

    student_overrides = load_student_overrides(score_path, student_overrides_path)
    missing_names = set(student_overrides) - set(df[TXT_STUDENT_NAME].astype(str).str.strip())
    if missing_names:
        raise ValueError(f"Student overrides do not match score records: {sorted(missing_names)}")
    if personalized_only:
        missing_intros = [
            name for name in df[TXT_STUDENT_NAME].astype(str).str.strip()
            if not student_overrides.get(name, {}).get("intro")
        ]
        if missing_intros:
            raise ValueError(f"Personalized-only mode requires an individual intro for every scored student: {missing_intros}")
    for name, entry in student_overrides.items():
        unknown_qids = set(entry["question_explanations"]) - set(qbank)
        if unknown_qids and not personalized_only:
            raise ValueError(f"Unknown question IDs in overrides for {name}: {sorted(unknown_qids)}")

    threshold1, threshold2 = compute_thresholds(full_score)

    def feedback_for_student(row):
        entry = student_overrides.get(str(row[TXT_STUDENT_NAME]).strip(), {})
        if personalized_only and not entry.get("question_explanations"):
            return add_score_to_intro(entry["intro"], row[TXT_SCORE], full_score)
        intros = (intro_full, intro_high, intro_medium, intro_low)
        if "intro" in entry:
            intros = (entry["intro"],) * 4
        student_bank = qbank
        student_exact, student_parent = exact_map, parent_map
        if entry.get("question_explanations"):
            student_bank = {**qbank, **entry["question_explanations"]}
            student_exact, student_parent = build_question_index(student_bank)
        if personalized_only:
            items = resolve_requested_items(
                extract_question_ids(row[TXT_WRONG_QIDS]), student_exact, student_parent,
            )
            if any(item["actual"] is None for item in items):
                raise ValueError(f"Incomplete individual question explanations for {row[TXT_STUDENT_NAME]}.")
        return build_feedback(
            row[TXT_SCORE], row[TXT_WRONG_QIDS], *intros,
            threshold1, threshold2, full_score,
            student_bank, student_exact, student_parent,
            parent_status=parent_status,
            student_name=str(row[TXT_STUDENT_NAME]).strip(),
            parent_qbank=parent_qbank,
            parent_exact_map=parent_exact_map,
            parent_parent_map=parent_parent_map,
            parent_focus=parent_focus,
            focus_bank=focus_bank,
            core_bank=core_bank,
        )

    out = pd.DataFrame(
        {
            TXT_STUDENT_NAME: df[TXT_STUDENT_NAME].astype(str).str.strip(),
            TXT_SCORE: df[TXT_SCORE],
            TXT_WRONG_QIDS: df[TXT_WRONG_QIDS],
            TXT_FEEDBACK: df.apply(feedback_for_student, axis=1),
        }
    )

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    out.to_excel(output, index=False)
    if personalized_only:
        text = "\n\n".join(
            f"{row[TXT_STUDENT_NAME]}\n{row[TXT_FEEDBACK]}" for _, row in out.iterrows()
        )
        output.with_suffix(".txt").write_text(text + "\n", encoding="utf-8")
    return out


def parse_args():
    parser = argparse.ArgumentParser(description="Generate parent feedback directly from a raw score workbook.")
    parser.add_argument("score_path", help="Path to the raw score workbook.")
    parser.add_argument("config_path", help="Path to the lecture config workbook.")
    parser.add_argument("output_path", help="Output feedback workbook path.")
    parser.add_argument("--sheet", default=0, help="Worksheet name or index, default 0.")
    parser.add_argument("--student-overrides", help="Optional per-student intro and explanation overrides JSON.")
    parser.add_argument(
        "--parent-status",
        action="store_true",
        help="Use compact evidence-bounded parent output and optional 家长摘要 config column.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
    generate_feedback(
        args.score_path, args.config_path, args.output_path, score_sheet=sheet,
        student_overrides_path=args.student_overrides,
        parent_status=args.parent_status,
    )
