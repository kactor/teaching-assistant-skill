# Installation for agents on Windows, macOS, and Linux

The repository contains source code, references, tests, a blank feedback template, and a font asset. It does not contain student data or a Python environment.

## Required software by operating system

### Windows 10 or Windows 11

Install:

- Git for Windows, if you need to clone the repository
- Python 3.12 x64 from [python.org](https://www.python.org/downloads/windows/)
- PowerShell 5.1 or PowerShell 7
- Internet access to the configured Python package index

Enable **Add Python to PATH** in the Python installer. Windows PowerShell is included with Windows 10 and Windows 11.

### macOS

Install:

- Git, from Xcode Command Line Tools or [git-scm.com](https://git-scm.com/download/mac)
- Python 3.12 or newer from [python.org](https://www.python.org/downloads/macos/) or Homebrew
- Terminal or another shell
- Internet access to the configured Python package index

Homebrew is optional. The skill does not require Microsoft Excel, WPS, LibreOffice, or a separately installed PDF reader for its Python workflows.

### Linux

Install:

- Git
- Python 3.11 or newer
- the Python `venv` and `pip` packages from the distribution when they are split out, such as `python3-venv` and `python3-pip`
- Bash
- Internet access to the configured Python package index

Ubuntu and Debian users can install the system prerequisites with:

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-pip
```

### WSL

Use the Linux instructions inside the WSL distribution. Keep the skill and its workspace inside the same WSL filesystem when possible.

## Python packages

The installer creates an isolated `.runtime` environment and installs these pinned packages:

```text
openpyxl==3.1.5
pandas==3.0.2
PyMuPDF==1.26.7
pypdf==6.8.0
PyYAML==6.0.3
```

Their normal dependencies, including NumPy, are installed automatically. Do not install these packages globally.

## Install the runtime

The same cross-platform Python installer works on every supported operating system.

Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
$Python = & py -3.12 .\scripts\install_runtime.py
& $Python .\scripts\check_runtime.py --quick
```

macOS, Linux, or WSL:

```bash
PYTHON="$(python3 scripts/install_runtime.py)"
"$PYTHON" scripts/check_runtime.py --quick
```

If the host uses another Python executable, replace `python3` with that executable. It must be Python 3.11 or newer.

The installer creates `.runtime/` beside the skill files. The directory is ignored by Git and can be recreated on another machine.

## Run the tests

Windows PowerShell:

```powershell
& $Python -m unittest discover -s tests -p "test_*.py"
& $Python -m py_compile scripts\*.py
```

macOS, Linux, or WSL:

```bash
"$PYTHON" -m unittest discover -s tests -p 'test_*.py'
"$PYTHON" -m py_compile scripts/*.py
```

## Use the skill with an agent

Tell the agent to read `SKILL.md`, then install the runtime with the command for its operating system. Give the bundled scripts the runtime path printed by the installer.

Keep teaching workbooks, lesson PDFs, scans, generated feedback, and class workspaces outside this repository.
