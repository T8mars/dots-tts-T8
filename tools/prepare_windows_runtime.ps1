[CmdletBinding()]
param(
    [string]$PythonVersion = "3.10.20",
    [string]$TorchVersion = "2.8.0",
    [string]$TorchIndexUrl = "https://download.pytorch.org/whl/cu128",
    [string]$UvExecutable = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$RuntimeDirectory = Join-Path $ProjectRoot ".runtime-venv"
$PythonInstallDirectory = Join-Path $ProjectRoot ".python"
$UvCacheDirectory = Join-Path $ProjectRoot ".uv-cache"
$ConstraintFile = Join-Path $ProjectRoot "constraints\t8-windows.txt"

if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot "pyproject.toml"))) {
    throw "Project root validation failed: $ProjectRoot"
}

if (-not $UvExecutable) {
    $LocalUv = Join-Path $ProjectRoot ".venv\Scripts\uv.exe"
    $UvCommand = Get-Command uv -ErrorAction SilentlyContinue
    if ($UvCommand) {
        $UvExecutable = $UvCommand.Source
    } elseif (Test-Path -LiteralPath $LocalUv) {
        $UvExecutable = $LocalUv
    } else {
        throw "uv was not found. Install the pinned builder first: python -m pip install uv==0.12.5"
    }
}

$UvExecutable = [System.IO.Path]::GetFullPath($UvExecutable)
if (-not (Test-Path -LiteralPath $UvExecutable)) {
    throw "uv executable does not exist: $UvExecutable"
}

$env:UV_CACHE_DIR = $UvCacheDirectory
$env:UV_LINK_MODE = "copy"

Write-Host "[T8] Installing managed CPython $PythonVersion"
& $UvExecutable python install $PythonVersion --install-dir $PythonInstallDirectory --no-bin --no-registry --compile-bytecode
if ($LASTEXITCODE -ne 0) { throw "uv python install failed with exit code $LASTEXITCODE" }

$ManagedPython = Get-ChildItem -LiteralPath $PythonInstallDirectory -Directory |
    Where-Object { $_.Name -like "cpython-$PythonVersion-windows-x86_64-*" } |
    ForEach-Object { Join-Path $_.FullName "python.exe" } |
    Where-Object { Test-Path -LiteralPath $_ } |
    Select-Object -First 1
if (-not $ManagedPython) { throw "Managed Python $PythonVersion was not found." }

$RuntimePython = Join-Path $RuntimeDirectory "Scripts\python.exe"
if (-not (Test-Path -LiteralPath $RuntimePython)) {
    Write-Host "[T8] Creating isolated runtime environment"
    & $UvExecutable venv $RuntimeDirectory --python $ManagedPython --seed
    if ($LASTEXITCODE -ne 0) { throw "uv venv failed with exit code $LASTEXITCODE" }
}

$ActualPython = & $RuntimePython -c "import sys; print('.'.join(map(str, sys.version_info[:3])))"
if ($ActualPython.Trim() -ne $PythonVersion) {
    throw "Existing runtime uses Python $ActualPython, expected $PythonVersion. Move it aside and rerun."
}

Write-Host "[T8] Installing PyTorch $TorchVersion with CUDA 12.8"
& $UvExecutable pip install --python $RuntimePython --index-url $TorchIndexUrl "torch==$TorchVersion" "torchaudio==$TorchVersion"
if ($LASTEXITCODE -ne 0) { throw "PyTorch installation failed with exit code $LASTEXITCODE" }

Write-Host "[T8] Installing the dots.tts Windows dependency lock with local ASR support"
$EditableProject = "${ProjectRoot}[edit_playground_asr]"
& $UvExecutable pip install --python $RuntimePython -c $ConstraintFile -e $EditableProject
if ($LASTEXITCODE -ne 0) { throw "dots.tts dependency installation failed with exit code $LASTEXITCODE" }
& $UvExecutable pip install --python $RuntimePython -c $ConstraintFile "hf-xet==1.6.0"
if ($LASTEXITCODE -ne 0) { throw "hf-xet installation failed with exit code $LASTEXITCODE" }

& $RuntimePython -m pip check
if ($LASTEXITCODE -ne 0) { throw "pip check found broken requirements." }

$ReportJson = & $RuntimePython (Join-Path $ProjectRoot "scripts\t8_environment_report.py") --json
if ($LASTEXITCODE -ne 0) { throw "Runtime environment report failed." }
$ReportJson | Set-Content -LiteralPath (Join-Path $RuntimeDirectory "T8_RUNTIME.json") -Encoding utf8

Write-Host "[T8] Runtime ready: $RuntimePython"
Write-Output $ReportJson
