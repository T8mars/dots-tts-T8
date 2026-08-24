param(
    [string]$PortableRoot = "D:\dots-tts\desktop\out\T8star-Aix-dots-tts-win32-x64",
    [int]$WaitSeconds = 12
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Executable = Join-Path $PortableRoot "T8star-Aix-dots-tts.exe"
$UserData = Join-Path $ProjectRoot "desktop\.smoke-userdata"

if (-not (Test-Path -LiteralPath $Executable)) {
    throw "Packaged desktop executable is missing: $Executable"
}
New-Item -ItemType Directory -Force -Path $UserData | Out-Null

$RootProcess = Start-Process `
    -FilePath $Executable `
    -ArgumentList "--user-data-dir=$UserData" `
    -PassThru `
    -WindowStyle Hidden

try {
    Start-Sleep -Seconds $WaitSeconds
    $PackageProcesses = @(
        Get-CimInstance Win32_Process | Where-Object {
            $_.ExecutablePath -and $_.ExecutablePath.StartsWith(
                $PortableRoot,
                [System.StringComparison]::OrdinalIgnoreCase
            )
        }
    )
    if ($PackageProcesses.Count -eq 0 -or $RootProcess.HasExited) {
        throw "Packaged desktop exited before the smoke-test window elapsed."
    }
    [pscustomobject]@{
        ready = $true
        root_pid = $RootProcess.Id
        process_count = $PackageProcesses.Count
        user_data = $UserData
    } | ConvertTo-Json -Compress | Write-Output
}
finally {
    $PackageProcesses = @(
        Get-CimInstance Win32_Process | Where-Object {
            $_.ExecutablePath -and $_.ExecutablePath.StartsWith(
                $PortableRoot,
                [System.StringComparison]::OrdinalIgnoreCase
            )
        }
    )
    foreach ($PackageProcess in $PackageProcesses) {
        Stop-Process -Id $PackageProcess.ProcessId -Force -ErrorAction SilentlyContinue
    }
}
