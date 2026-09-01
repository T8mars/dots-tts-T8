param(
    [string]$Version = "0.6.1",
    [string]$NodeVersion = "0.6.1",
    [string]$PreviousPortableRoot = "",
    [string]$PreviousVersion = "0.6.0",
    [string]$ReleaseRoot = "",
    [ValidateSet("rar", "7z")]
    [string]$Format = "7z",
    [int]$PartSizeMB = 1800,
    [switch]$SkipPublishParts
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PortableRoot = Join-Path $ProjectRoot "desktop\out\T8star-Aix-dots-tts-win32-x64"
if ($ReleaseRoot) {
    $ReleaseRoot = [System.IO.Path]::GetFullPath($ReleaseRoot)
}
else {
    $ReleaseRoot = Join-Path $ProjectRoot "release"
}
$NodeSource = Join-Path $ProjectRoot "comfyui-dots-tts-T8"
$NodeTarget = Join-Path $PortableRoot "ComfyUI-Node\comfyui-dots-tts-T8"

if (-not (Test-Path -LiteralPath (Join-Path $PortableRoot "T8star-Aix-dots-tts.exe"))) {
    throw "Packaged desktop executable is missing. Run npm run package in desktop first."
}
if (-not (Test-Path -LiteralPath $NodeSource)) {
    throw "ComfyUI node source is missing: $NodeSource"
}

New-Item -ItemType Directory -Force -Path $ReleaseRoot | Out-Null
New-Item -ItemType Directory -Force -Path $NodeTarget | Out-Null

& robocopy $NodeSource $NodeTarget /E /PURGE `
    /XD .git .github __pycache__ .pytest_cache tests `
    /XF AGENTS.md *.pyc *.pyo node.zip | Out-Host
if ($LASTEXITCODE -gt 7) {
    throw "robocopy failed with exit code $LASTEXITCODE"
}

$CompanionFiles = @(
    "README_T8_INTEGRATION.md",
    "RELEASE_NOTES_v$Version.md",
    "SECURITY_AUDIT_v$Version.md",
    "THIRD_PARTY_NOTICES_T8.md",
    "DISCLAIMER_T8.md",
    "LICENSE"
)
foreach ($FileName in $CompanionFiles) {
    Copy-Item -LiteralPath (Join-Path $ProjectRoot $FileName) -Destination $PortableRoot -Force
}

$ManifestPython = Join-Path $ProjectRoot ".runtime-venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $ManifestPython)) {
    throw "Runtime Python is required to create BUILDINFO/FILEMANIFEST."
}
& $ManifestPython (Join-Path $ProjectRoot "tools\build_source_manifest.py") `
    --project-root $ProjectRoot --portable-root $PortableRoot `
    --version $Version --archiver $Format
if ($LASTEXITCODE -ne 0) {
    throw "Build provenance creation failed with exit code $LASTEXITCODE"
}

$ArchiveBase = "T8star-Aix-dots-tts-v$Version-win32-x64"
if ($Format -eq "rar") {
    $Archiver = "C:\Program Files\WinRAR\Rar.exe"
    if (-not (Test-Path -LiteralPath $Archiver)) {
        throw "WinRAR command-line archiver was not found at $Archiver"
    }
    $ArchivePath = Join-Path $ReleaseRoot "$ArchiveBase.rar"
    if (Test-Path -LiteralPath $ArchivePath) {
        Remove-Item -LiteralPath $ArchivePath -Force
    }
    Push-Location (Split-Path -Parent $PortableRoot)
    try {
        & $Archiver a -r -m3 -ma5 -idq $ArchivePath (Split-Path -Leaf $PortableRoot)
        if ($LASTEXITCODE -ne 0) { throw "RAR creation failed with exit code $LASTEXITCODE" }
    }
    finally {
        Pop-Location
    }
}
else {
    $Archiver = "C:\Program Files\7-Zip\7z.exe"
    if (-not (Test-Path -LiteralPath $Archiver)) {
        throw "7-Zip was not found at $Archiver"
    }
    $ArchivePath = Join-Path $ReleaseRoot "$ArchiveBase.7z"
    if (Test-Path -LiteralPath $ArchivePath) {
        Remove-Item -LiteralPath $ArchivePath -Force
    }
    Push-Location (Split-Path -Parent $PortableRoot)
    try {
        & $Archiver a -t7z -mx=3 -mmt=on $ArchivePath (Split-Path -Leaf $PortableRoot)
        if ($LASTEXITCODE -ne 0) { throw "7z creation failed with exit code $LASTEXITCODE" }
    }
    finally {
        Pop-Location
    }
}

$PublishArtifacts = @()
if (-not $SkipPublishParts) {
    $RuntimePython = Join-Path $ProjectRoot ".runtime-venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $RuntimePython)) {
        throw "Runtime Python is required to split the desktop archive."
    }
    $ResolvedReleaseRoot = [System.IO.Path]::GetFullPath($ReleaseRoot).TrimEnd('\') + '\'
    Get-ChildItem -LiteralPath $ReleaseRoot -File -Filter "$([System.IO.Path]::GetFileName($ArchivePath)).part*" |
        ForEach-Object {
            $Candidate = [System.IO.Path]::GetFullPath($_.FullName)
            if (-not $Candidate.StartsWith(
                $ResolvedReleaseRoot,
                [System.StringComparison]::OrdinalIgnoreCase
            )) {
                throw "Refusing to remove a release part outside the release directory: $Candidate"
            }
            Remove-Item -LiteralPath $Candidate -Force
        }
    & $RuntimePython (Join-Path $ProjectRoot "tools\split_release_asset.py") `
        $ArchivePath --output-dir $ReleaseRoot --version $Version `
        --part-size-mib $PartSizeMB
    if ($LASTEXITCODE -ne 0) {
        throw "Desktop archive splitting failed with exit code $LASTEXITCODE"
    }
    $PartsManifest = Join-Path $ReleaseRoot "desktop-full-v$Version-parts.json"
    $Parts = @(Get-ChildItem -LiteralPath $ReleaseRoot -File `
        -Filter "$([System.IO.Path]::GetFileName($ArchivePath)).part*" | `
        Sort-Object Name | ForEach-Object FullName)
    if (-not $Parts -or -not (Test-Path -LiteralPath $PartsManifest)) {
        throw "Desktop publish parts were not created."
    }
    $JoinScript = Join-Path $ReleaseRoot "Join-T8star-Aix-dots-tts.ps1"
    Copy-Item -LiteralPath (Join-Path $ProjectRoot "installer\Join-T8star-Aix-dots-tts.ps1") `
        -Destination $JoinScript -Force
    $PublishArtifacts = $Parts + @($PartsManifest, $JoinScript)
}

$NodeArchive = Join-Path $ReleaseRoot "comfyui-dots-tts-T8-v$NodeVersion.zip"
if (Test-Path -LiteralPath $NodeArchive) {
    Remove-Item -LiteralPath $NodeArchive -Force
}
$ResolvedReleaseRoot = [System.IO.Path]::GetFullPath($ReleaseRoot).TrimEnd('\') + '\'
Get-ChildItem -LiteralPath $ReleaseRoot -File -Filter "comfyui-dots-tts-T8-v*.zip" |
    Where-Object { $_.FullName -ne $NodeArchive } |
    ForEach-Object {
        $Candidate = [System.IO.Path]::GetFullPath($_.FullName)
        if (-not $Candidate.StartsWith(
            $ResolvedReleaseRoot,
            [System.StringComparison]::OrdinalIgnoreCase
        )) {
            throw "Refusing to remove a node archive outside the release directory: $Candidate"
        }
        Remove-Item -LiteralPath $Candidate -Force
    }
$SevenZip = "C:\Program Files\7-Zip\7z.exe"
if (-not (Test-Path -LiteralPath $SevenZip)) {
    throw "7-Zip is required for the standalone ComfyUI node archive."
}
Push-Location $ProjectRoot
try {
    & $SevenZip a -tzip -mx=7 $NodeArchive "comfyui-dots-tts-T8" `
        "-xr!.git" "-xr!.github" "-xr!__pycache__" "-xr!.pytest_cache" `
        "-xr!tests" "-xr!AGENTS.md" "-xr!*.pyc" "-xr!*.pyo" "-xr!node.zip"
    if ($LASTEXITCODE -ne 0) { throw "Node ZIP creation failed with exit code $LASTEXITCODE" }
}
finally {
    Pop-Location
}

$UpdateArtifacts = @()
if ($PreviousPortableRoot) {
    $PreviousPortableRoot = [System.IO.Path]::GetFullPath($PreviousPortableRoot)
    if (-not (Test-Path -LiteralPath (Join-Path $PreviousPortableRoot "resources\app.asar"))) {
        throw "Previous portable root is invalid: $PreviousPortableRoot"
    }
    $RuntimePython = Join-Path $ProjectRoot ".runtime-venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $RuntimePython)) {
        throw "Runtime Python is required to build the desktop update: $RuntimePython"
    }
    & $RuntimePython (Join-Path $ProjectRoot "tools\build_desktop_update.py") `
        --previous-root $PreviousPortableRoot `
        --current-root $PortableRoot `
        --output-dir $ReleaseRoot `
        --version $Version `
        --from-version $PreviousVersion `
        --notes "T8star-Aix dots.tts v${Version}: speech editing, isolated ASR, diagnostic bundles, VRAM guidance, and reproducible split releases."
    if ($LASTEXITCODE -ne 0) {
        throw "Desktop delta update creation failed with exit code $LASTEXITCODE"
    }
    $UpdateArchive = Join-Path $ReleaseRoot "desktop-update-v$Version-from-v$PreviousVersion.zip"
    $UpdateManifest = Join-Path $ReleaseRoot "desktop-update.json"
    if (-not (Test-Path -LiteralPath $UpdateArchive) -or
        -not (Test-Path -LiteralPath $UpdateManifest)) {
        throw "Desktop delta update artifacts are missing."
    }
    $UpdateArtifacts = @($UpdateArchive, $UpdateManifest)
}
else {
    $ExistingManifest = Join-Path $ReleaseRoot "desktop-update.json"
    if (Test-Path -LiteralPath $ExistingManifest) {
        $ExistingUpdate = Get-Content -LiteralPath $ExistingManifest -Raw |
            ConvertFrom-Json
        if ([string]$ExistingUpdate.version -ne $Version) {
            throw "Existing desktop update manifest targets v$($ExistingUpdate.version), expected v$Version."
        }
        $ExistingArchive = Join-Path $ReleaseRoot ([string]$ExistingUpdate.asset_name)
        if (-not (Test-Path -LiteralPath $ExistingArchive)) {
            throw "Existing desktop update asset is missing: $ExistingArchive"
        }
        $ExistingItem = Get-Item -LiteralPath $ExistingArchive
        $ExistingHash = Get-FileHash -LiteralPath $ExistingArchive -Algorithm SHA256
        if ($ExistingItem.Length -ne [long]$ExistingUpdate.asset_size -or
            $ExistingHash.Hash.ToLowerInvariant() -ne [string]$ExistingUpdate.asset_sha256) {
            throw "Existing desktop update asset does not match desktop-update.json."
        }
        $UpdateArtifacts = @($ExistingArchive, $ExistingManifest)
    }
}

$Artifacts = @($ArchivePath, $NodeArchive) + $PublishArtifacts + $UpdateArtifacts
$ChecksumPath = Join-Path $ReleaseRoot "SHA256SUMS.txt"
$ChecksumLines = foreach ($Artifact in $Artifacts) {
    $Hash = Get-FileHash -LiteralPath $Artifact -Algorithm SHA256
    "{0}  {1}" -f $Hash.Hash.ToLowerInvariant(), (Split-Path -Leaf $Artifact)
}
$ChecksumLines | Set-Content -LiteralPath $ChecksumPath -Encoding ascii

$Artifacts | ForEach-Object {
    $Item = Get-Item -LiteralPath $_
    [pscustomobject]@{
        File = $Item.FullName
        Bytes = $Item.Length
        Sha256 = (Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant()
    }
} | Format-Table -AutoSize
