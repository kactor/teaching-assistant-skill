[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
$PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue

if ($null -ne $PythonLauncher) {
    & $PythonLauncher.Source -3.12 (Join-Path $ScriptDir "install_runtime.py")
    if ($LASTEXITCODE -eq 0) { exit 0 }
    & $PythonLauncher.Source -3 (Join-Path $ScriptDir "install_runtime.py")
    exit $LASTEXITCODE
}

if ($null -ne $PythonCommand) {
    & $PythonCommand.Source (Join-Path $ScriptDir "install_runtime.py")
    exit $LASTEXITCODE
}

throw "Python 3.11 or newer is required. Install Python and enable Add Python to PATH."
