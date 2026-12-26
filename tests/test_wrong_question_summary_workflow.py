from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_wrong_question_summary_workflow.py"
spec = importlib.util.spec_from_file_location("wrong_question_summary_tested", SCRIPT)
workflow = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = workflow
spec.loader.exec_module(workflow)


def fill_sheet(sheet, lecture, wrong, homework):
    sheet.append([f"第{lecture}讲课前测和第{lecture - 1}讲加油站情况统计"])
    sheet.append(["姓名", "课前测得分", None, "加油站作业"])
    sheet.append([None, "总分", "错误题号", "完成", "错误题号"])
    sheet.append(["学生甲", 12, wrong, "√", homework])


class WrongQuestionSummaryTests(unittest.TestCase):
    def test_includes_substitute_lesson_on_second_sheet_of_nonstandard_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            cls = Path(temp) / "classes/am"
            raw = cls / "raw_scores"
            raw.mkdir(parents=True)
            regular = openpyxl.Workbook()
            fill_sheet(regular.active, 4, "2；5", "1")
            regular.save(raw / "lecture4_raw_scores.xlsx")
            substitute = openpyxl.Workbook()
            fill_sheet(substitute.active, 4, "2；5", "1")
            fill_sheet(substitute.create_sheet("Sheet2"), 5, "3；6", "7,8(已更正)")
            substitute.save(raw / "早上(1).xlsx")

            output = workflow.build_class_summary(cls)
            headers, students = workflow.read_summary_rows(output)

            self.assertIn("第5讲测试", headers)
            self.assertEqual(len(students), 1)
            self.assertEqual(students["学生甲"]["第4讲测试"], "2；5")
            self.assertEqual(students["学生甲"]["第5讲测试"], "3；6")
            self.assertEqual(students["学生甲"]["第4讲作业"], "7；8")

    def test_prefers_canonical_lecture_file_over_an_older_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            cls = Path(temp) / "classes/am"
            raw = cls / "raw_scores"
            raw.mkdir(parents=True)
            for name, wrong in [("lecture4_raw_scores.xlsx", "2；5"), ("旧副本.xlsx", "5")]:
                book = openpyxl.Workbook()
                fill_sheet(book.active, 4, wrong, "全对")
                book.save(raw / name)
            output = workflow.build_class_summary(cls)
            _, students = workflow.read_summary_rows(output)
            self.assertEqual(students["学生甲"]["第4讲测试"], "2；5")

    def test_does_not_infer_missing_wrong_questions_from_scores(self):
        with tempfile.TemporaryDirectory() as temp:
            cls = Path(temp) / "classes/am"
            raw = cls / "raw_scores"
            raw.mkdir(parents=True)
            book = openpyxl.Workbook()
            fill_sheet(book.active, 5, None, "1")
            book.save(raw / "代课表.xlsx")
            output = workflow.build_class_summary(cls)
            _, students = workflow.read_summary_rows(output)
            self.assertEqual(students["学生甲"]["第5讲测试"], "")
            self.assertEqual(students["学生甲"]["第4讲作业"], "1")


if __name__ == "__main__":
    unittest.main()
