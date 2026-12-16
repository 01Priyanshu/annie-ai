# Desktop and Start Menu shortcuts that open Annie in its own window (no browser, no console).
# Opening it starts Annie in the background if it isn't running.
#   powershell -ExecutionPolicy Bypass -File .\install_shortcuts.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"
$icon = Join-Path $root "annie\app\annie.ico"
if (-not (Test-Path $pythonw)) { throw "Run setup.ps1 first (no .venv found)." }
if (-not (Test-Path $icon)) { & $pythonw -c "from annie_core.app import make_icon; make_icon()" }

$shell = New-Object -ComObject WScript.Shell
$places = @([Environment]::GetFolderPath("Desktop"), (Join-Path ([Environment]::GetFolderPath("Programs")) ""))
foreach ($dir in $places) {
    $link = $shell.CreateShortcut((Join-Path $dir "Annie.lnk"))
    $link.TargetPath = $pythonw
    $link.Arguments = "-m annie.app"
    $link.WorkingDirectory = $root
    $link.IconLocation = "$icon,0"
    $link.Description = "Annie, your local voice companion"
    $link.Save()
    Write-Host "Shortcut: $(Join-Path $dir 'Annie.lnk')"
}
Write-Host "Done. Open Annie from the Desktop or Start Menu (right-click it there to pin it to the taskbar)."
