# On ANOTHER laptop (not the one running Annie): a "Annie" shortcut that opens her from the main laptop.
# Needs this repo (git pull) with a .venv that has pywebview (pip install pywebview), and Tailscale on.
$root = $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $py)) { $py = (Get-Command pythonw.exe -ErrorAction Stop).Source }
$shell = New-Object -ComObject WScript.Shell
foreach ($dir in @([Environment]::GetFolderPath("Desktop"), (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"))) {
    $lnk = $shell.CreateShortcut((Join-Path $dir "Annie (remote).lnk"))
    $lnk.TargetPath = $py
    $lnk.Arguments = "-m annie_core.client"
    $lnk.WorkingDirectory = $root
    $icon = Join-Path $root "annie\app\annie_core.ico"
    if (Test-Path $icon) { $lnk.IconLocation = $icon }
    $lnk.Save()
}
Write-Host "Made 'Annie (remote)' on the Desktop and in the Start menu."
