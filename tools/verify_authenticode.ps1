[CmdletBinding()]
param(
    [string]$PackageRoot = "",
    [switch]$RequireSigned
)

$ErrorActionPreference = "Stop"
$SecurityModule = Join-Path $PSHOME "Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1"
if (Test-Path -LiteralPath $SecurityModule) {
    Import-Module -Name $SecurityModule -Force -ErrorAction Stop
}
$ProjectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
if (-not $PackageRoot) {
    $PackageRoot = Join-Path $ProjectRoot "desktop\out\T8star-Aix-dots-tts-win32-x64"
}
$ResolvedPackage = [System.IO.Path]::GetFullPath($PackageRoot)
$ExpectedRoot = [System.IO.Path]::GetFullPath(
    (Join-Path $ProjectRoot "desktop\out")
).TrimEnd('\') + '\'
if (-not $ResolvedPackage.StartsWith($ExpectedRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "PackageRoot must be under the desktop output directory: $ResolvedPackage"
}

$Targets = @(
    (Join-Path $ResolvedPackage "T8star-Aix-dots-tts.exe")
)
$Missing = @($Targets | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
if ($Missing.Count) { throw "Signing targets are missing: $($Missing -join ', ')" }

$Reports = foreach ($Target in $Targets) {
    $Signature = Get-AuthenticodeSignature -LiteralPath $Target
    [pscustomobject]@{
        File = $Target
        Status = [string]$Signature.Status
        Subject = if ($Signature.SignerCertificate) { $Signature.SignerCertificate.Subject } else { "" }
        Thumbprint = if ($Signature.SignerCertificate) { $Signature.SignerCertificate.Thumbprint } else { "" }
        Timestamp = if ($Signature.TimeStamperCertificate) { $Signature.TimeStamperCertificate.Subject } else { "" }
    }
}
$Reports | Format-Table -AutoSize
$Invalid = @($Reports | Where-Object { $_.Status -ne "Valid" })
if ($RequireSigned -and $Invalid.Count) {
    throw "Authenticode verification failed for $($Invalid.Count) release target(s)."
}
