from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill


SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_DIR / "scripts" / "run_daily_summary_workflow.py"


def load_workflow_module():
    spec = importlib.util.spec_from_file_location("daily_summary_workflow", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


workflow = load_workflow_module()


class DailySummaryWorkflowTests(unittest.TestCase):
    def make_payload(self):
        return {
            "sheet_name": "\u521d\u4e09\u7269\u7406S+",
            "source_kind": "homework",
            "lectures": [
                {
                    "lecture_no": 2,
                    "source_pages": [1, 5],
                    "title": "\u5b87\u5b99\u822a\u5929",
                    "title_origin": "inferred",
                    "key_points": [
                        "\u4e07\u6709\u5f15\u529b\u63d0\u4f9b\u536b\u661f\u5706\u5468\u8fd0\u52a8\u7684\u5411\u5fc3\u529b",
                        "\u8f68\u9053\u534a\u5f84\u4f1a\u5f71\u54cd\u901f\u5ea6\u548c\u5468\u671f",
                    ],
                    "learning_keys": [
                        "\u5148\u660e\u786e\u8f68\u9053\u534a\u5f84\u7684\u51e0\u4f55\u542b\u4e49",
                        "\u6bd4\u8f83\u536b\u661f\u65f6\u8981\u786e\u8ba4\u4e2d\u5fc3\u5929\u4f53\u76f8\u540c",
                    ],
                    "homework": "\u7b2c2\u8bb2\u52a0\u6cb9\u7ad9",
                },
                {
                    "lecture_no": 3,
                    "source_pages": [6, 9],
                    "title": "\u5929\u4f53\u8d28\u91cf\u4e0e\u5bc6\u5ea6",
                    "title_origin": "source",
                    "key_points": [
                        "\u536b\u661f\u5468\u671f\u548c\u8f68\u9053\u534a\u5f84\u53ef\u7528\u4e8e\u6c42\u4e2d\u5fc3\u5929\u4f53\u8d28\u91cf",
                        "\u5929\u4f53\u534a\u5f84\u548c\u8d28\u91cf\u53ef\u8fdb\u4e00\u6b65\u8054\u7cfb\u5e73\u5747\u5bc6\u5ea6",
                    ],
                    "learning_keys": [
                        "\u8f68\u9053\u9ad8\u5ea6\u4e0d\u80fd\u76f4\u63a5\u4ee3\u66ff\u8f68\u9053\u534a\u5f84",
                        "\u5148\u63a8\u5bfc\u4e00\u822c\u8868\u8fbe\u5f0f\u518d\u4ee3\u5165\u6bd4\u4f8b",
                    ],
                    "homework": "\u7b2c3\u8bb2\u52a0\u6cb9\u7ad9",
                },
            ],
        }

    def write_template(self, path: Path):
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Template"
        sheet["A1"] = "\u8bb2\u6b21"
        sheet["B1"] = "\u603b\u7ed3\u6587\u5b57"
        sheet["A2"] = "stale"
        sheet["B2"] = "stale"
        sheet["A3"] = "stale2"
        sheet["B3"] = "stale2"
        sheet["A2"].font = Font(name="Microsoft YaHei", bold=True)
        sheet["A2"].fill = PatternFill(fill_type="solid", fgColor="FFEAF2F8")
        sheet["B2"].alignment = Alignment(vertical="top", wrap_text=True)
        sheet.row_dimensions[2].height = 260
        sheet.column_dimensions["A"].width = 12
        sheet.column_dimensions["B"].width = 95
        workbook.save(path)

    def test_writes_template_compatible_workbook(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            payload_path = root / "payload.json"
            template_path = root / "template.xlsx"
            output_path = root / "output.xlsx"
            payload_path.write_text(json.dumps(self.make_payload()), encoding="utf-8")
            self.write_template(template_path)

            workflow.write_workbook(
                str(payload_path), str(output_path), str(template_path)
            )

            workbook = openpyxl.load_workbook(output_path, data_only=True)
            sheet = workbook[workbook.sheetnames[0]]
            self.assertEqual(sheet.title, "\u521d\u4e09\u7269\u7406S+")
            self.assertEqual((sheet.max_row, sheet.max_column), (3, 2))
            self.assertEqual(sheet["A2"].value, "\u7b2c2\u8bb2")
            self.assertEqual(sheet["A3"].value, "\u7b2c3\u8bb2")
            self.assertTrue(sheet["A2"].font.bold)
            self.assertEqual(sheet["A2"].fill.fgColor.rgb, "FFEAF2F8")
            summary = sheet["B2"].value
            self.assertTrue(summary.startswith("\U0001f31f\U0001f31f\u4eca\u65e5\u5b66\u4e60\u7b2c2\u8bb2\u2014\u2014\u5b87\u5b99\u822a\u5929"))
            for heading in ("\u672c\u8282\u91cd\u70b9", "\u5b66\u4e60\u5173\u952e", "\u8bfe\u540e\u4f5c\u4e1a", "\u8bfe\u524d\u6d4b\u60c5\u51b5"):
                self.assertEqual(summary.count(heading), 1)
            self.assertNotIn("stale", summary)

    def test_rejects_missing_lecture_in_range(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            payload = self.make_payload()
            payload["lectures"][1]["lecture_no"] = 4
            payload_path = root / "payload.json"
            payload_path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "continuous"):
                workflow.load_payload(payload_path)

    def test_rejects_out_of_order_lectures(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            payload = self.make_payload()
            payload["lectures"].reverse()
            payload_path = root / "payload.json"
            payload_path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "continuous"):
                workflow.load_payload(payload_path)

    def test_writes_default_layout_without_template(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            payload = self.make_payload()
            payload["lectures"] = payload["lectures"][:1]
            payload_path = root / "payload.json"
            output_path = root / "output.xlsx"
            payload_path.write_text(json.dumps(payload), encoding="utf-8")

            workflow.write_workbook(str(payload_path), str(output_path))

            workbook = openpyxl.load_workbook(output_path, data_only=True)
            sheet = workbook[workbook.sheetnames[0]]
            self.assertEqual(sheet["A1"].value, "\u8bb2\u6b21")
            self.assertEqual(sheet["B1"].value, "\u603b\u7ed3\u6587\u5b57")
            self.assertEqual(sheet.column_dimensions["A"].width, 12)
            self.assertEqual(sheet.column_dimensions["B"].width, 95)
            self.assertTrue(sheet["B2"].alignment.wrap_text)


if __name__ == "__main__":
    unittest.main()
