param(
    [Parameter(Mandatory = $true)]
    [string]$Manifest,
    [string]$PartsDirectory = "",
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$ManifestPath = (Resolve-Path -LiteralPath $Manifest).Path
$ManifestData = Get-Content -Raw -LiteralPath $ManifestPath | ConvertFrom-Json
if ([int]$ManifestData.schema_version -ne 1) {
    throw "Unsupported desktop parts manifest schema."
}
$Root = if ($PartsDirectory) {
    (Resolve-Path -LiteralPath $PartsDirectory).Path
} else {
    Split-Path -Parent $ManifestPath
}
$OutputPath = if ($Output) {
    [System.IO.Path]::GetFullPath($Output)
} else {
    Join-Path $Root ([string]$ManifestData.archive.name)
}
$Temporary = "$OutputPath.partial"
$Sha = [System.Security.Cryptography.SHA256]::Create()
$Destination = [System.IO.File]::Open($Temporary, [System.IO.FileMode]::Create)
try {
    $ExpectedIndex = 1
    foreach ($Part in $ManifestData.parts) {
        if ([int]$Part.index -ne $ExpectedIndex) { throw "Part order is invalid." }
        $Name = [string]$Part.name
        if ([System.IO.Path]::GetFileName($Name) -ne $Name) { throw "Unsafe part name." }
        $PartPath = Join-Path $Root $Name
        $Item = Get-Item -LiteralPath $PartPath
        if ($Item.Length -ne [int64]$Part.size) { throw "Part size mismatch: $Name" }
        $Hash = (Get-FileHash -LiteralPath $PartPath -Algorithm SHA256).Hash
        if ($Hash -ne [string]$Part.sha256) { throw "Part SHA-256 mismatch: $Name" }
        $Source = [System.IO.File]::OpenRead($PartPath)
        try { $Source.CopyTo($Destination) } finally { $Source.Dispose() }
        $ExpectedIndex++
    }
} finally {
    $Destination.Dispose()
    $Sha.Dispose()
}
$Result = Get-Item -LiteralPath $Temporary
if ($Result.Length -ne [int64]$ManifestData.archive.size) {
    throw "Reassembled archive size mismatch."
}
$ArchiveHash = (Get-FileHash -LiteralPath $Temporary -Algorithm SHA256).Hash
if ($ArchiveHash -ne [string]$ManifestData.archive.sha256) {
    throw "Reassembled archive SHA-256 mismatch."
}
Move-Item -LiteralPath $Temporary -Destination $OutputPath -Force
Write-Host "Verified archive: $OutputPath"
