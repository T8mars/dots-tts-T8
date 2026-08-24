param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$DesktopRoot = Join-Path $ProjectRoot "desktop"
$ManifestPath = Join-Path $ProjectRoot "manifests\ffmpeg_windows.json"
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
$CacheRoot = Join-Path $DesktopRoot ".vendor-cache"
$ArchivePath = Join-Path $CacheRoot "ffmpeg-lgpl-shared.zip"
$VendorParent = Join-Path $DesktopRoot ".vendor"
$VendorRoot = Join-Path $VendorParent "ffmpeg"
$SevenZip = "C:\Program Files\7-Zip\7z.exe"

if (-not (Test-Path -LiteralPath $SevenZip)) {
    throw "7-Zip is required at $SevenZip"
}
New-Item -ItemType Directory -Force -Path $CacheRoot, $VendorParent | Out-Null

$ArchiveValid = $false
if (Test-Path -LiteralPath $ArchivePath) {
    $Item = Get-Item -LiteralPath $ArchivePath
    $Hash = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash
    $ArchiveValid = (
        $Item.Length -eq [int64]$Manifest.archive_size -and
        $Hash -eq $Manifest.archive_sha256
    )
}
if (-not $ArchiveValid) {
    if (Test-Path -LiteralPath $ArchivePath) {
        Remove-Item -LiteralPath $ArchivePath -Force
    }
    Invoke-WebRequest -Uri $Manifest.archive_url -OutFile $ArchivePath
    $Item = Get-Item -LiteralPath $ArchivePath
    $Hash = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash
    if (
        $Item.Length -ne [int64]$Manifest.archive_size -or
        $Hash -ne $Manifest.archive_sha256
    ) {
        throw "Downloaded FFmpeg archive failed size/SHA-256 validation."
    }
}

$Staging = Join-Path $VendorParent ("ffmpeg-staging-" + [guid]::NewGuid().ToString("N"))
$StagingFull = [System.IO.Path]::GetFullPath($Staging)
$VendorGuard = [System.IO.Path]::GetFullPath($VendorParent).TrimEnd("\") + "\"
if (-not $StagingFull.StartsWith($VendorGuard, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Unsafe FFmpeg staging path: $StagingFull"
}
New-Item -ItemType Directory -Force -Path (Join-Path $Staging "bin") | Out-Null
try {
    $Root = [string]$Manifest.archive_root
    & $SevenZip e -y -bd ("-o" + (Join-Path $Staging "bin")) $ArchivePath `
        ($Root + "\bin\ffmpeg.exe") ($Root + "\bin\*.dll") | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "FFmpeg binaries could not be extracted." }
    & $SevenZip e -y -bd ("-o" + $Staging) $ArchivePath `
        ($Root + "\LICENSE.txt") | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "FFmpeg license could not be extracted." }

    foreach ($File in $Manifest.files) {
        $Candidate = Join-Path $Staging ([string]$File.path).Replace("/", "\")
        if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) {
            throw "FFmpeg runtime file is missing: $($File.path)"
        }
        $Item = Get-Item -LiteralPath $Candidate
        $Hash = (Get-FileHash -LiteralPath $Candidate -Algorithm SHA256).Hash
        if ($Item.Length -ne [int64]$File.size -or $Hash -ne $File.sha256) {
            throw "FFmpeg runtime file failed validation: $($File.path)"
        }
    }

    if (Test-Path -LiteralPath $VendorRoot) {
        if (-not $Force) {
            throw "FFmpeg runtime already exists. Re-run with -Force to replace it."
        }
        $ResolvedTarget = [System.IO.Path]::GetFullPath($VendorRoot)
        if (-not $ResolvedTarget.StartsWith($VendorGuard, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to remove FFmpeg outside .vendor: $ResolvedTarget"
        }
        Remove-Item -LiteralPath $ResolvedTarget -Recurse -Force
    }
    Move-Item -LiteralPath $Staging -Destination $VendorRoot
}
finally {
    if (Test-Path -LiteralPath $StagingFull) {
        Remove-Item -LiteralPath $StagingFull -Recurse -Force
    }
}

& (Join-Path $VendorRoot "bin\ffmpeg.exe") -version | Select-Object -First 1
