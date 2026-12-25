param(
    [ValidateSet("Argon", "Carbon", "Claude", "Helium", "Hydrogen", "Neon")]
    [string]$Preset = "Argon",
    [string]$GeminiDir = "$HOME\.gemini"
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$candidates = @(
    (Join-Path $scriptDir "install.py"),
    (Join-Path (Split-Path -Parent $scriptDir) "install.py"),
    (Join-Path $GeminiDir "antigravity\prompting\google\install.py")
)

foreach ($cand in $candidates) {
    if (Test-Path $cand) {
        & python $cand --gemini-dir $GeminiDir --preset $Preset --no-hook --no-skill
        exit $LASTEXITCODE
    }
}

Write-Error "install.py not found. Run install.py from the gemjailbreak repository first."
exit 1
