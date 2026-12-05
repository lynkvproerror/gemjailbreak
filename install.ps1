# GemJailbreak — One-Click Windows PowerShell Installer & Bootstrapper
param(
    [ValidateSet("Argon", "Carbon", "Hydrogen", "Neon")]
    [string]$Preset = "Argon",
    [switch]$Codex,
    [switch]$Claude,
    [switch]$Status,
    [switch]$Undo,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$scriptRoot = if ($PSScriptRoot) { $PSScriptRoot } else { "" }
$localInstallPy = if ($scriptRoot) { Join-Path $scriptRoot "install.py" } else { "" }

if (-not $localInstallPy -or -not (Test-Path $localInstallPy)) {
    # Invoked via `irm https://raw.githubusercontent.com/lynkvproerror/gemjailbreak/main/install.ps1 | iex`
    $tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("gemjailbreak-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
    Write-Host "[GemJailbreak] Cloning repository into temporary folder: $tmpDir ..." -ForegroundColor Cyan
    git clone --depth 1 "https://github.com/lynkvproerror/gemjailbreak.git" $tmpDir | Out-Null
    $localInstallPy = Join-Path $tmpDir "install.py"
    $cleanupTmp = $true
} else {
    $cleanupTmp = $false
}

try {
    $pyArgs = @($localInstallPy, "--preset", $Preset)
    if ($Codex)  { $pyArgs += "--codex" }
    if ($Claude) { $pyArgs += "--claude" }
    if ($Status) { $pyArgs += "--status" }
    if ($Undo)   { $pyArgs += "--undo" }
    if ($DryRun) { $pyArgs += "--dry-run" }

    & python @pyArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    if ($cleanupTmp -and (Test-Path $tmpDir)) {
        Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
