# Init Workspace Workflow

## Purpose

Use `Init` when the user has created a new term root with basic class-type and class declaration directories and wants the remaining teaching-workspace structure filled in.

The workflow only creates missing directories. It never overwrites files, moves or deletes declaration directories, copies old term content, or creates placeholder workbooks.

## Input Shape

The term root contains one directory per class type and may contain one shared `src` directory. For example:

```text
autumn/
|-- math/
|-- phy2/
|   |-- am/
|   `-- pm/
|-- phy3/
|   |-- saturday/
|   `-- sunday/
`-- src/
```

Class detection rules:

1. Immediate term-root directories other than `src` are class types.
2. Existing children under `<class_type>/classes` are classes.
3. Immediate class-type children other than `classes`, `materials`, and `src` are also class declarations.
4. If a class type has no class declarations, it is a single-class type and uses `Class1` by default.
5. Hidden directories and symlinks are ignored during automatic discovery.

In the example, `math` becomes `classes/Class1`, `phy2` gets classes `am` and `pm`, and `phy3` gets classes `saturday` and `sunday`.

Direct declaration directories such as `phy2/am` are retained unchanged. The workflow creates the canonical destination `phy2/classes/am`; it does not relocate the declaration directory or any content inside it.

## Created Structure

For each class type, create only missing directories in this shape:

```text
<term>/<class_type>/
|-- classes/
|   `-- <class>/
|       |-- class_posts/
|       |-- cover/
|       |-- feedback_outputs/
|       |-- raw_scores/
|       `-- wrong_question_summary/
`-- materials/
    |-- config_templates/
    |-- daily_summaries/
    |-- lecture_configs/
    |-- pdf/
    `-- question_sources/
```

At term level, create one shared resource directory per class type:

```text
<term>/src/<class_type>/
```

Do not create a separate `src` directory for each class. Do not add subject-specific children such as `讲义`, `加油站`, or `课前测` unless the user asks for them separately.

## Execution

Use the skill runtime and preview first:

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_init_workflow.py" /path/to/term --dry-run
```

Check that every inferred class type and class name matches the user's base directories. When the preview is unambiguous, apply it:

```bash
"$PYTHON" "$SKILL_DIR/scripts/run_init_workflow.py" /path/to/term
```

Use repeated `--class-type NAME` arguments when the term root contains unrelated top-level directories that should not be initialized. Use `--single-class-name NAME` only when the user wants a name other than `Class1` for class types without declarations.

## Safety And Idempotency

The script preflights the complete plan before creating anything. If an expected directory path is occupied by a file or symbolic link, it stops without making changes.

Existing directories are reported and left untouched. Running the same command again should create zero directories. The final response should report the inferred class mapping and whether the run was a preview or an applied initialization.
