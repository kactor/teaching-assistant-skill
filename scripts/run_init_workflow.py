from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


TERM_RESERVED_DIRS = {"src"}
CLASS_TYPE_RESERVED_DIRS = {"classes", "materials", "src"}
MATERIAL_DIRS = (
    "config_templates",
    "daily_summaries",
    "lecture_configs",
    "pdf",
    "question_sources",
)
CLASS_DIRS = (
    "class_posts",
    "cover",
    "feedback_outputs",
    "raw_scores",
    "wrong_question_summary",
)


def validate_name(name: str, field_name: str) -> str:
    value = name.strip()
    if not value or value in {".", ".."} or "/" in value or "\\" in value:
        raise ValueError(f"Invalid {field_name}: {name!r}")
    if value.startswith("."):
        raise ValueError(f"Hidden names are not allowed for {field_name}: {name!r}")
    return value


def visible_directories(path: Path) -> list[Path]:
    return sorted(
        [
            item
            for item in path.iterdir()
            if item.is_dir() and not item.is_symlink() and not item.name.startswith(".")
        ],
        key=lambda item: item.name.casefold(),
    )


@dataclass(frozen=True)
class ClassTypeLayout:
    name: str
    classes: tuple[str, ...]
    direct_declarations: tuple[str, ...]
    used_single_class_default: bool


@dataclass(frozen=True)
class InitResult:
    term_root: Path
    layouts: tuple[ClassTypeLayout, ...]
    created: tuple[Path, ...]
    existing: tuple[Path, ...]
    dry_run: bool


def discover_class_type_names(term_root: Path, requested: list[str] | None) -> list[str]:
    if requested:
        names = [validate_name(name, "class type") for name in requested]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate --class-type values are not allowed")
        for name in names:
            class_type_path = term_root / name
            if not class_type_path.is_dir():
                raise FileNotFoundError(f"Class-type directory not found: {class_type_path}")
        return names

    names = [
        item.name
        for item in visible_directories(term_root)
        if item.name not in TERM_RESERVED_DIRS
    ]
    if not names:
        raise ValueError(f"No class-type directories found under {term_root}")
    return names


def discover_class_layout(class_type_path: Path, single_class_name: str) -> ClassTypeLayout:
    classes_path = class_type_path / "classes"
    canonical_names: list[str] = []
    if classes_path.is_dir():
        canonical_names = [item.name for item in visible_directories(classes_path)]

    direct_names = [
        item.name
        for item in visible_directories(class_type_path)
        if item.name not in CLASS_TYPE_RESERVED_DIRS
    ]
    class_names = sorted(set(canonical_names + direct_names), key=str.casefold)
    used_default = not class_names
    if used_default:
        class_names = [single_class_name]

    return ClassTypeLayout(
        name=class_type_path.name,
        classes=tuple(class_names),
        direct_declarations=tuple(direct_names),
        used_single_class_default=used_default,
    )


def unique_paths(paths: list[Path]) -> list[Path]:
    result: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path not in seen:
            seen.add(path)
            result.append(path)
    return result


def build_directory_plan(term_root: Path, layouts: list[ClassTypeLayout]) -> list[Path]:
    paths = [term_root / "src"]
    for layout in layouts:
        class_type_path = term_root / layout.name
        materials_path = class_type_path / "materials"
        classes_path = class_type_path / "classes"

        paths.extend(
            [
                term_root / "src" / layout.name,
                materials_path,
                *(materials_path / name for name in MATERIAL_DIRS),
                classes_path,
            ]
        )
        for class_name in layout.classes:
            class_path = classes_path / class_name
            paths.append(class_path)
            paths.extend(class_path / name for name in CLASS_DIRS)
    return unique_paths(paths)


def ensure_no_file_conflicts(paths: list[Path]) -> None:
    conflicts = [
        path
        for path in paths
        if path.is_symlink() or (path.exists() and not path.is_dir())
    ]
    if conflicts:
        details = "\n".join(f"- {path}" for path in conflicts)
        raise FileExistsError(
            f"Expected directories are occupied by files or symbolic links:\n{details}"
        )


def run_init_workflow(
    term_root: str,
    class_types: list[str] | None = None,
    single_class_name: str = "Class1",
    dry_run: bool = False,
) -> InitResult:
    root = Path(term_root).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Term root does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Term root is not a directory: {root}")
    if root == Path(root.anchor):
        raise ValueError("The filesystem root cannot be used as a term root")

    default_class = validate_name(single_class_name, "single-class name")
    class_type_names = discover_class_type_names(root, class_types)
    layouts = [discover_class_layout(root / name, default_class) for name in class_type_names]
    plan = build_directory_plan(root, layouts)
    ensure_no_file_conflicts(plan)

    existing = tuple(path for path in plan if path.is_dir())
    missing = [path for path in plan if not path.exists()]
    if not dry_run:
        for path in missing:
            path.mkdir(parents=True, exist_ok=True)

    return InitResult(
        term_root=root,
        layouts=tuple(layouts),
        created=tuple(missing),
        existing=existing,
        dry_run=dry_run,
    )


def relative_path(path: Path, root: Path) -> str:
    return str(path.relative_to(root))


def format_result(result: InitResult) -> str:
    lines = [
        f"mode={'DRY_RUN' if result.dry_run else 'APPLY'}",
        f"term_root={result.term_root}",
    ]
    for layout in result.layouts:
        source = "single-class default" if layout.used_single_class_default else "detected"
        lines.append(f"class_type={layout.name} classes={','.join(layout.classes)} source={source}")
        if layout.direct_declarations:
            lines.append(
                f"direct_declarations_kept={layout.name}:"
                f"{','.join(layout.direct_declarations)}"
            )

    action = "would_create" if result.dry_run else "created"
    for path in result.created:
        lines.append(f"{action}={relative_path(path, result.term_root)}")
    lines.append(f"{action}_count={len(result.created)}")
    lines.append(f"existing_count={len(result.existing)}")
    return "\n".join(lines)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Initialize missing teaching-workspace directories for one term."
    )
    parser.add_argument("term_root", help="Existing term root such as <workspace_root>/autumn")
    parser.add_argument(
        "--class-type",
        dest="class_types",
        action="append",
        help="Class-type directory name to include; repeat for multiple values",
    )
    parser.add_argument(
        "--single-class-name",
        default="Class1",
        help="Class name used when a class type has no class declarations",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the inferred layout without creating directories",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    result = run_init_workflow(
        term_root=args.term_root,
        class_types=args.class_types,
        single_class_name=args.single_class_name,
        dry_run=args.dry_run,
    )
    print(format_result(result))
