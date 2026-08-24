param(
    [string]$PortableRoot = "D:\dots-tts\desktop\out\T8star-Aix-dots-tts-win32-x64"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$OutputsRoot = Join-Path $ProjectRoot "outputs"
$LinkPath = Join-Path $OutputsRoot "中文路径验收"

if (Test-Path -LiteralPath $LinkPath) {
    $Existing = Get-Item -LiteralPath $LinkPath -Force
    if ($Existing.LinkType -ne "Junction" -or
        -not $Existing.FullName.StartsWith($OutputsRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to replace an unexpected Unicode smoke-test path."
    }
    Remove-Item -LiteralPath $Existing.FullName -Force
}

New-Item -ItemType Junction -Path $LinkPath -Target $PortableRoot | Out-Null
try {
    $Resources = Join-Path $LinkPath "resources"
    $Python = Join-Path $Resources "cpython-3.10.20-windows-x86_64-none\python.exe"
    $env:PYTHONPATH = @(
        (Join-Path $Resources "site-packages"),
        (Join-Path $Resources "src"),
        $Resources
    ) -join ";"
    $env:PYTHONNOUSERSITE = "1"
    & $Python -c "import json, torch, dots_tts_t8; print(json.dumps({'unicode_path': True, 'cuda': torch.cuda.is_available(), 'package': dots_tts_t8.__version__}))"
    if ($LASTEXITCODE -ne 0) {
        throw "Unicode path runtime probe failed."
    }
}
finally {
    $Junction = Get-Item -LiteralPath $LinkPath -Force
    if ($Junction.LinkType -ne "Junction" -or
        -not $Junction.FullName.StartsWith($OutputsRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Unicode smoke-test cleanup target changed unexpectedly."
    }
    Remove-Item -LiteralPath $Junction.FullName -Force
}
