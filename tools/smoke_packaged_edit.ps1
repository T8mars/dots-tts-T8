param(
    [string]$PortableRoot = "D:\dots-tts\desktop\out\T8star-Aix-dots-tts-win32-x64",
    [string]$ModelDir = "D:\dots-tts\models\dots.tts.edit",
    [string]$SourceAudio = "D:\dots-tts\outputs\soar-text-only-smoke.wav",
    [string]$OutputAudio = "D:\dots-tts\outputs\packaged-edit-replace-smoke.wav",
    [int]$Port = 17863
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Resources = Join-Path $PortableRoot "resources"
$Python = Join-Path $Resources "cpython-3.10.20-windows-x86_64-none\python.exe"
$AppScript = Join-Path $Resources "apps\edit_playground\app.py"
$SmokeScript = Join-Path $ProjectRoot "tools\smoke_edit_runtime.py"
$StdoutLog = Join-Path $ProjectRoot "outputs\packaged-edit.stdout.log"
$StderrLog = Join-Path $ProjectRoot "outputs\packaged-edit.stderr.log"

foreach ($RequiredPath in @($Python, $AppScript, $SmokeScript, $ModelDir, $SourceAudio)) {
    if (-not (Test-Path -LiteralPath $RequiredPath)) {
        throw "Required packaged Edit smoke-test path is missing: $RequiredPath"
    }
}

$env:PYTHONPATH = @(
    (Join-Path $Resources "site-packages"),
    (Join-Path $Resources "src"),
    $Resources
) -join ";"
$env:PYTHONNOUSERSITE = "1"
$env:PYTHONUTF8 = "1"

$Arguments = @(
    $AppScript,
    "--host", "127.0.0.1",
    "--port", "$Port",
    "--model-name-or-path", $ModelDir,
    "--output-dir", (Join-Path $ProjectRoot "outputs\packaged-edit"),
    "--history-root", (Join-Path $ProjectRoot "outputs\packaged-edit-history"),
    "--precision", "bfloat16",
    "--no-optimize",
    "--skip-warmup"
)

$Process = Start-Process `
    -FilePath $Python `
    -ArgumentList $Arguments `
    -PassThru `
    -WindowStyle Hidden `
    -RedirectStandardOutput $StdoutLog `
    -RedirectStandardError $StderrLog

$Health = $null
try {
    for ($Attempt = 0; $Attempt -lt 120; $Attempt++) {
        if ($Process.HasExited) { break }
        try {
            $Health = Invoke-RestMethod `
                -Uri "http://127.0.0.1:$Port/api/healthz" `
                -TimeoutSec 2
            if ($Health.frontend -eq "ready" -and $Health.model -eq "ready") {
                break
            }
        }
        catch {
            # Importing the packaged CUDA stack can take tens of seconds.
        }
        Start-Sleep -Seconds 1
    }
    if ($null -eq $Health -or $Health.frontend -ne "ready" -or $Health.model -ne "ready") {
        Get-Content -LiteralPath $StderrLog -Tail 80
        throw "Packaged Edit Playground did not become ready."
    }
    if ([bool]$Health.optimize) {
        throw "Packaged Edit Playground unexpectedly enabled torch.compile optimization."
    }
    $Index = Invoke-WebRequest `
        -Uri "http://127.0.0.1:$Port/" `
        -UseBasicParsing `
        -TimeoutSec 5
    if ($Index.StatusCode -ne 200 -or $Index.RawContentLength -le 0) {
        throw "Packaged Edit Playground frontend is unavailable."
    }
    [pscustomobject]@{
        ready = $true
        frontend = $Health.frontend
        model = $Health.model
        runtime_loaded = $Health.runtime_loaded
        optimize = $Health.optimize
        precision = $Health.precision
        index_bytes = $Index.RawContentLength
        pid = $Process.Id
    } | ConvertTo-Json -Compress | Write-Output
}
finally {
    if (-not $Process.HasExited) {
        Stop-Process -Id $Process.Id -Force
    }
    $Process.WaitForExit()
}

& $Python $SmokeScript `
    --model-dir $ModelDir `
    --source-audio $SourceAudio `
    --source-text "SOAR 模型已经通过真实文本转语音验证。" `
    --instruction "SOAR 模型已经通过<del>真实</del>完整文本转语音验证。" `
    --target-text "SOAR 模型已经通过完整文本转语音验证。" `
    --output $OutputAudio
if ($LASTEXITCODE -ne 0) {
    throw "Packaged Edit runtime inference failed with exit code $LASTEXITCODE."
}
