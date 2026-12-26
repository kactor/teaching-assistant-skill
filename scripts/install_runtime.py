from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path


MIN_PYTHON = (3, 11)


def run(command: list[str], *, capture_output: bool = False) -> str:
    result = subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture_output else sys.stderr,
    )
    return result.stdout.strip() if capture_output else ""


def has_pip(python_path: Path) -> bool:
    result = subprocess.run(
        [str(python_path), "-m", "pip", "--version"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        raise SystemExit(
            f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer is required, "
            f"but this interpreter is {sys.version.split()[0]}."
        )

    skill_dir = Path(__file__).resolve().parent.parent
    runtime_value = os.environ.get("SHIT_RUNTIME_DIR")
    runtime_dir = Path(runtime_value).expanduser().resolve() if runtime_value else skill_dir / ".runtime"
    runtime_python = runtime_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    requirements = skill_dir / "requirements.txt"
    check_script = skill_dir / "scripts" / "check_runtime.py"

    if not runtime_python.exists() or not has_pip(runtime_python):
        if runtime_dir.exists():
            shutil.rmtree(runtime_dir)
        runtime_dir.parent.mkdir(parents=True, exist_ok=True)
        uv = shutil.which("uv")
        if uv:
            run([uv, "venv", str(runtime_dir), "--python", sys.executable, "--seed"])
        else:
            venv.EnvBuilder(with_pip=True, clear=False).create(runtime_dir)
    if not has_pip(runtime_python):
        run([str(runtime_python), "-m", "ensurepip", "--upgrade"])
    if not has_pip(runtime_python):
        raise SystemExit("The Python installation could not provide pip inside the virtual environment.")

    run([str(runtime_python), "-m", "pip", "install", "--upgrade", "pip", "--disable-pip-version-check"])
    run(
        [
            str(runtime_python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            str(requirements),
        ]
    )
    run([str(runtime_python), str(check_script), "--quiet"])
    print(runtime_python)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
