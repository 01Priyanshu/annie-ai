# Personalize the complete upstream desktop companion, then run its setup.
# The original setup.ps1 downloads dependencies/models; see ANNIE.md first.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Install Node.js LTS from https://nodejs.org/ before full setup; the desktop avatar needs the dashboard build."
}
if (-not (Test-Path "personal.yaml")) {
    Copy-Item "profiles\annie.yaml" "personal.yaml"
    Write-Host "Created Annie's personal profile (local AI, Nirvana Crystl audio)."
} else {
    Write-Host "Keeping existing personal.yaml. Review audio devices and cloud flags if using an older profile."
}

& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "setup.ps1")
if ($LASTEXITCODE -ne 0) { throw "Upstream setup failed. Review its error above, then rerun setup_annie.ps1." }

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$avatar = Join-Path $PSScriptRoot "dashboard\public\avatar\sanae.vrm"
if (-not (Test-Path $avatar)) {
    Write-Host "Building the original VRM character from the upstream sample pipeline..."
    & $python -m sanae.avatar.lookalike
    if ($LASTEXITCODE -ne 0) { throw "Avatar build failed. A matching VRM supplied by Manas can also be placed at dashboard\public\avatar\sanae.vrm." }
} else {
    Write-Host "Keeping the existing VRM character."
}

Push-Location "dashboard"
try {
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "Dashboard build failed." }
} finally {
    Pop-Location
}
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "install_shortcuts.ps1")
if ($LASTEXITCODE -ne 0) { throw "Creating Annie shortcuts failed." }

Write-Host ""
Write-Host "Annie's base setup is ready."
Write-Host "1. Check audio: .\annie.bat --list-devices"
Write-Host "2. Enrol your voice: .\annie.bat --enroll-voice"
Write-Host "3. Open the native desktop app: .\start_annie.bat"
Write-Host "The expressive Qwen voice has separate setup/assets; female Piper is its fallback. See ANNIE.md."
