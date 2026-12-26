from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT_PATH = SKILL_DIR / "scripts" / "run_init_workflow.py"


def load_workflow_module():
    spec = importlib.util.spec_from_file_location("init_workflow", SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


workflow = load_workflow_module()


class InitWorkflowTests(unittest.TestCase):
    def make_term(self, root: Path) -> Path:
        term = root / "autumn"
        (term / "math").mkdir(parents=True)
        (term / "phy2" / "am").mkdir(parents=True)
        (term / "phy2" / "pm").mkdir(parents=True)
        (term / "phy3" / "saturday").mkdir(parents=True)
        (term / "phy3" / "sunday").mkdir(parents=True)
        (term / "src" / "math").mkdir(parents=True)
        (term / "src" / "math" / "keep.txt").write_text("keep", encoding="utf-8")
        return term

    def test_dry_run_detects_layout_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            term = self.make_term(Path(temp_dir))

            result = workflow.run_init_workflow(str(term), dry_run=True)

            mappings = {layout.name: layout.classes for layout in result.layouts}
            self.assertEqual(mappings["math"], ("Class1",))
            self.assertEqual(mappings["phy2"], ("am", "pm"))
            self.assertEqual(mappings["phy3"], ("saturday", "sunday"))
            self.assertFalse((term / "math" / "classes").exists())
            self.assertGreater(len(result.created), 0)

    def test_apply_is_idempotent_and_preserves_declarations(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            term = self.make_term(Path(temp_dir))

            first = workflow.run_init_workflow(str(term))

            self.assertGreater(len(first.created), 0)
            for material_dir in workflow.MATERIAL_DIRS:
                self.assertTrue((term / "math" / "materials" / material_dir).is_dir())
            for class_dir in workflow.CLASS_DIRS:
                self.assertTrue((term / "math" / "classes" / "Class1" / class_dir).is_dir())
                self.assertTrue((term / "phy2" / "classes" / "am" / class_dir).is_dir())
                self.assertTrue((term / "phy3" / "classes" / "sunday" / class_dir).is_dir())
            self.assertTrue((term / "src" / "math").is_dir())
            self.assertTrue((term / "src" / "phy2").is_dir())
            self.assertTrue((term / "src" / "phy3").is_dir())
            self.assertTrue((term / "phy2" / "am").is_dir())
            self.assertTrue((term / "phy3" / "saturday").is_dir())
            self.assertEqual((term / "src" / "math" / "keep.txt").read_text(), "keep")

            second = workflow.run_init_workflow(str(term))
            self.assertEqual(second.created, ())

    def test_file_conflict_stops_before_any_directory_is_created(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            term = Path(temp_dir) / "autumn"
            (term / "math").mkdir(parents=True)
            (term / "math" / "materials").write_text("conflict", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                workflow.run_init_workflow(str(term))

            self.assertFalse((term / "src").exists())
            self.assertFalse((term / "math" / "classes").exists())
            self.assertEqual((term / "math" / "materials").read_text(), "conflict")


if __name__ == "__main__":
    unittest.main()
