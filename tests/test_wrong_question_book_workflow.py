from __future__ import annotations

import hashlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import fitz
import openpyxl


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_wrong_question_book_workflow.py"
spec = importlib.util.spec_from_file_location("wrong_question_book_tested", SCRIPT)
workflow = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = workflow
spec.loader.exec_module(workflow)


class WrongQuestionBookTests(unittest.TestCase):
    def test_subsets_a_full_cjk_font_without_changing_the_question_page(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "phy2"
            cls = root / "classes/am"
            sources = root / "materials/question_sources"
            sources.mkdir(parents=True)
            (cls / "cover").mkdir(parents=True)
            (cls / "wrong_question_summary").mkdir()

            source = sources / "test_source.pdf"
            with fitz.open() as doc:
                page = doc.new_page()
                page.insert_font(fontname="source-cjk", fontbuffer=fitz.Font("cjk").buffer)
                page.insert_text((72, 100), "第1讲第1题：温故知新 ABC 123", fontname="source-cjk")
                doc.save(source, deflate=True)
            with fitz.open() as doc:
                doc.new_page().insert_text((72, 72), "Wrong questions")
                doc.save(cls / "cover/cover.pdf")
            book = openpyxl.Workbook()
            book.active.append(["学生姓名", "第1讲测试"])
            book.active.append(["学生甲", "1"])
            book.save(cls / "wrong_question_summary/summary.xlsx")
            (sources / "lecture_map.txt").write_text("1,1,0\n", encoding="utf-8")

            result = workflow.run_wrong_question_book_workflow(str(cls), lecture_range="1-1")
            output = Path(result["output_dir"]) / "学生甲_错题集.pdf"
            self.assertEqual(result["success"], 1)
            self.assertEqual(result["failed"], 0)
            self.assertLess(output.stat().st_size, source.stat().st_size * 0.75)
            with fitz.open(source) as original, fitz.open(output) as generated:
                self.assertEqual(len(generated), 2)
                self.assertEqual(generated[0].get_text().strip(), "学生甲")
                self.assertEqual(generated[1].get_text(), original[0].get_text())
                self.assertEqual(
                    hashlib.sha256(generated[1].get_pixmap().samples).digest(),
                    hashlib.sha256(original[0].get_pixmap().samples).digest(),
                )


if __name__ == "__main__":
    unittest.main()
