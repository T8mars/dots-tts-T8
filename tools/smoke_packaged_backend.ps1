param(
    [string]$PortableRoot = "D:\dots-tts\desktop\out\T8star-Aix-dots-tts-win32-x64",
    [string]$ModelDir = "D:\dots-tts\models\dots.tts-mf-2steps",
    [int]$Port = 17862
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Resources = Join-Path $PortableRoot "resources"
$Python = Join-Path $Resources "cpython-3.10.20-windows-x86_64-none\python.exe"
$AppScript = Join-Path $Resources "apps\gradio\app.py"
$StdoutLog = Join-Path $ProjectRoot "outputs\packaged-backend.stdout.log"
$StderrLog = Join-Path $ProjectRoot "outputs\packaged-backend.stderr.log"

foreach ($RequiredPath in @($Python, $AppScript, $ModelDir)) {
    if (-not (Test-Path -LiteralPath $RequiredPath)) {
        throw "Required packaged-backend smoke-test path is missing: $RequiredPath"
    }
}

$env:PYTHONPATH = @(
    (Join-Path $Resources "site-packages"),
    (Join-Path $Resources "src"),
    $Resources
) -join ";"
$env:PYTHONNOUSERSITE = "1"

$Arguments = @(
    $AppScript,
    "--host", "127.0.0.1",
    "--port", "$Port",
    "--model-name-or-path", $ModelDir,
    "--output-dir", (Join-Path $ProjectRoot "outputs\packaged-backend"),
    "--log-file", (Join-Path $ProjectRoot "outputs\packaged-backend.log"),
    "--execution-mode", "generate_stream",
    "--precision", "bfloat16",
    "--skip-warmup"
)

$Process = Start-Process `
    -FilePath $Python `
    -ArgumentList $Arguments `
    -PassThru `
    -WindowStyle Hidden `
    -RedirectStandardOutput $StdoutLog `
    -RedirectStandardError $StderrLog

$Ready = $false
$ProjectUiVisible = $false
$UiChecks = @{}
$ConfigProbe = @{}
try {
    for ($Attempt = 0; $Attempt -lt 120; $Attempt++) {
        if ($Process.HasExited) { break }
        try {
            $Response = Invoke-WebRequest `
                -Uri "http://127.0.0.1:$Port/" `
                -UseBasicParsing `
                -TimeoutSec 2
            if ($Response.StatusCode -eq 200) {
                $Ready = $true
                $ConfigResponse = Invoke-WebRequest `
                    -Uri "http://127.0.0.1:$Port/config" `
                    -UseBasicParsing `
                    -TimeoutSec 5
                $RawConfig = [System.Text.Encoding]::UTF8.GetString(
                    $ConfigResponse.RawContentStream.ToArray()
                )
                $ConfigProbe = @{
                    status = $ConfigResponse.StatusCode
                    media_type = [string]$ConfigResponse.Headers["Content-Type"]
                    bytes = $RawConfig.Length
                    qwen_asr = $RawConfig.Contains("Qwen/Qwen3-ASR-0.6B-hf")
                    prefix = $RawConfig.Substring(0, [Math]::Min(80, $RawConfig.Length))
                }
                $UiChecks = @{
                    project = $RawConfig.Contains("run_project_synthesis")
                    asr = $RawConfig.Contains("run_transcription_ui") -and
                        $RawConfig.Contains("Qwen/Qwen3-ASR-0.6B-hf")
                    timeline = $RawConfig.Contains("save_and_send_timeline_ui")
                }
                $ProjectUiVisible = -not ($UiChecks.Values -contains $false)
                break
            }
        }
        catch {
            # Startup can take tens of seconds while CUDA libraries are imported.
        }
        Start-Sleep -Seconds 1
    }

    $Report = [pscustomobject]@{
        ready = $Ready
        http_status = if ($Ready) { 200 } else { $null }
        project_ui_visible = $ProjectUiVisible
        ui_checks = $UiChecks
        config_probe = $ConfigProbe
        pid = $Process.Id
        exited_early = $Process.HasExited
        exit_code = if ($Process.HasExited) { $Process.ExitCode } else { $null }
        stdout = $StdoutLog
        stderr = $StderrLog
    }
    $Report | ConvertTo-Json -Compress | Write-Output

    if (-not $Ready) {
        Get-Content -LiteralPath $StderrLog -Tail 80
        throw "Packaged backend did not become ready."
    }
    if (-not $ProjectUiVisible) {
        throw "Packaged backend page does not contain the v0.6.1 ASR/timeline workbench."
    }
}
finally {
    if (-not $Process.HasExited) {
        Stop-Process -Id $Process.Id -Force
    }
    $Process.WaitForExit()
}
