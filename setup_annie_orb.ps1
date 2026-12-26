# Installs the new orb engine separately; old .venv, data and models stay available.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Write-Utf8File([string]$Path, [string]$Text) { [System.IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding($false))) }
$runtimePath = Join-Path $PSScriptRoot 'orb_runtime'
if (!(Test-Path (Join-Path $runtimePath 'pyproject.toml'))) { throw 'The orb runtime is missing. Pull the merged Annie update first.' }
if (!(Get-Command node -ErrorAction SilentlyContinue)) { throw 'Install Node.js 24 LTS, open a new PowerShell window, then run this script again.' }
$nodeVersion = [version]((& node --version).Trim().TrimStart('v'))
if ($nodeVersion.Major -lt 22 -or ($nodeVersion.Major -eq 22 -and $nodeVersion.Minor -lt 22)) { throw 'This engine needs Node.js 22.22+ or 24 LTS. Update Node.js, reopen PowerShell, then retry.' }
$python = & py -3.12 -c 'import sys; print(sys.executable)'
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12 and run setup again.' }
& $python -m pip install --user uv
if ($LASTEXITCODE -ne 0) { throw 'Could not install uv.' }
& $python -m uv sync --project $runtimePath --extra desktop --extra annie-desktop --extra browser
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed. Your previous environment is unchanged.' }
& npm.cmd --prefix (Join-Path $runtimePath 'frontend') ci
if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
& npm.cmd --prefix (Join-Path $runtimePath 'frontend') run build
if ($LASTEXITCODE -ne 0) { throw 'The orb interface build failed.' }
$modelPath = Join-Path $PSScriptRoot 'models\piper\en_US-hfc_female-medium.onnx'
New-Item -ItemType Directory -Force -Path (Split-Path $modelPath) | Out-Null
$modelUrl = 'https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/hfc_female/medium/en_US-hfc_female-medium.onnx'
foreach ($suffix in @('', '.json')) {
    $destination = "$modelPath$suffix"
    if (!(Test-Path $destination)) {
        $part = "$destination.part"
        Invoke-WebRequest -Uri "$modelUrl$suffix" -OutFile $part
        Move-Item -LiteralPath $part -Destination $destination
    }
}
$annieState = Join-Path $env:USERPROFILE '.annie-orb'
New-Item -ItemType Directory -Force -Path $annieState | Out-Null
$keys = Join-Path $annieState 'cloud-keys.env'
if (!(Test-Path $keys)) {
$keyContent = @'
# Local Ollama endpoint; the placeholder token is not a cloud credential.
ANNIE_PROVIDER=custom
ANNIE_API_BASE=http://127.0.0.1:11434/v1
ANNIE_API_KEY=ollama
ANNIE_BRAIN_MODEL=qwen3:4b-instruct
OMNIROUTE_LOCAL_FALLBACK=qwen3:4b-instruct
ANNIE_NUM_CTX=8192
ANNIE_LOCAL_MAX_TOKENS=160
ANNIE_STT_HOTWORDS=Annie, Hey Annie, WhatsApp, Chrome, YouTube
ANNIE_DESKTOP_STT=base.en
ANNIE_ALLOW_ONLINE_VOICE=0
ANNIE_CREATOR=Priyanshu Patra
'@
Write-Utf8File $keys $keyContent
}
$configPath = Join-Path $annieState 'config.toml'
if (!(Test-Path $configPath)) {
$configContent = @'
[engine]
default = "ollama"
[engine.ollama]
host = "http://127.0.0.1:11434"
[intelligence]
default_model = "qwen3:4b-instruct"
'@
Write-Utf8File $configPath $configContent
}
$desktop = Join-Path $annieState 'desktop.json'
if (!(Test-Path $desktop)) {
    $desktopContent = @{listening=$true; private_voice=$false; mic=''; voice=''; follow_up_s=0; pause_s=1.8} | ConvertTo-Json
    Write-Utf8File $desktop $desktopContent
}
Push-Location $runtimePath
try {
    & '.\.venv\Scripts\python.exe' -m annie.launcher --shortcut
    if ($LASTEXITCODE -ne 0) { Write-Warning 'The app is installed, but Windows shortcuts could not be updated. Use start_annie.bat.' }
} finally { Pop-Location }
Write-Host ''
Write-Host 'Annie orb setup is ready. Keep Ollama running, then run .\start_annie.bat.'
Write-Host 'On first launch, complete Settings > Your voice. Voice commands wait for owner enrollment.'
Write-Host 'The previous engine is available through .\start_annie_legacy.bat.'
