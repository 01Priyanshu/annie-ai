"""Open normal Chrome in a selected existing profile, without an automation session."""
import os
from pathlib import Path
import shutil
import subprocess


def open_chrome_profile(config, url="chrome://newtab/"):
    profile = str(config.get("chrome_profile") or "").strip()
    if not profile:
        return False
    if profile in {".", ".."} or profile.startswith("-") or any(c in profile for c in ("/", chr(92), chr(13), chr(10))):
        raise ValueError("Choose a Chrome profile directory such as Default or Profile 3")
    executable = config.get("chrome_executable") or shutil.which("chrome.exe") or shutil.which("google-chrome")
    if not executable:
        roots = [os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""),
                 os.environ.get("LOCALAPPDATA", "")]
        executable = next((str(Path(root) / "Google/Chrome/Application/chrome.exe") for root in roots
                           if root and (Path(root) / "Google/Chrome/Application/chrome.exe").is_file()), None)
    if not executable or not Path(executable).is_file():
        raise FileNotFoundError("Chrome executable not found; set browser.chrome_executable")
    # Refuse to silently create an empty profile when the chosen directory is mistyped.
    if os.name == "nt":
        data = Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/User Data"
        if not (data / profile).is_dir():
            raise FileNotFoundError(f"The selected Chrome profile {profile!r} was not found")
    if str(url).startswith("-"):
        raise ValueError("A URL is required, not a Chrome command-line option")
    subprocess.Popen([str(executable), f"--profile-directory={profile}", "--new-tab", url])
    return True
