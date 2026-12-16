"""Personal Chrome links must use the selected profile without a separate automation session."""
import os
from types import SimpleNamespace

import pytest

from annie_core import chromeprofile
from annie_core.tools import browser as browser_tools
from annie_core.tools import system
from annie_core.tools.registry import ToolRegistry


@pytest.fixture
def personal_chrome(tmp_path, monkeypatch):
    executable = tmp_path / "chrome.exe"
    executable.touch()
    local = tmp_path / "local"
    (local / "Google/Chrome/User Data/Profile 3").mkdir(parents=True)
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    return {"chrome_profile": "Profile 3", "chrome_executable": str(executable)}


def test_selected_profile_is_passed_as_a_single_normal_chrome_argument(personal_chrome, monkeypatch):
    calls = []
    monkeypatch.setattr(chromeprofile.subprocess, "Popen", lambda args: calls.append(args))
    assert chromeprofile.open_chrome_profile(personal_chrome, "https://www.youtube.com")
    assert calls == [[personal_chrome["chrome_executable"], "--profile-directory=Profile 3", "--new-tab", "https://www.youtube.com"]]
    assert not any("no-sandbox" in arg or "user-data-dir" in arg or "remote-debugging" in arg for arg in calls[0])


def test_app_and_website_use_the_same_profile_and_never_the_private_browser(personal_chrome, monkeypatch):
    calls = []
    monkeypatch.setattr(chromeprofile.subprocess, "Popen", lambda args: calls.append(args))
    monkeypatch.setattr("annie_core.events.current_origin", lambda: "voice")
    def forbidden(*args, **kwargs):
        pytest.fail("Personal-profile mode must not use another browser")
    monkeypatch.setattr(system.webbrowser, "open", forbidden)
    ctx = SimpleNamespace(cfg={"browser": personal_chrome, "apps": {"chrome": "chrome"}},
                          browser=SimpleNamespace(goto=forbidden))
    reg = ToolRegistry(ctx)
    system.register(reg)
    assert reg.run("open_app", {"name": "chrome"}) == "Opened Chrome in your selected profile."
    assert "Opened" in reg.run("open_website", {"target": "https://www.youtube.com"})
    assert [args[1] for args in calls] == ["--profile-directory=Profile 3"] * 2
    assert calls[-1][-1] == "https://www.youtube.com"


def test_personal_profile_does_not_construct_an_automation_browser(personal_chrome, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("A separate browser must not be constructed")
    monkeypatch.setattr(browser_tools, "BrowserSession", forbidden)
    reg = ToolRegistry(SimpleNamespace(cfg={"browser": {**personal_chrome, "enabled": True}}, browser=None))
    browser_tools.register(reg)
    assert reg.context.browser is None
    assert not any(name.startswith("browser_") for name in reg.tools)


@pytest.mark.parametrize("profile", ["../Profile 3", "Profile/3", "Profile" + chr(92) + "3", "--incognito", "Profile\n3"])
def test_invalid_profile_never_launches_chrome(profile, personal_chrome, monkeypatch):
    monkeypatch.setattr(chromeprofile.subprocess, "Popen", lambda *args: pytest.fail("Unexpected launch"))
    with pytest.raises(ValueError):
        chromeprofile.open_chrome_profile({**personal_chrome, "chrome_profile": profile})


def test_url_cannot_add_a_chrome_flag(personal_chrome, monkeypatch):
    monkeypatch.setattr(chromeprofile.subprocess, "Popen", lambda *args: pytest.fail("Unexpected launch"))
    with pytest.raises(ValueError):
        chromeprofile.open_chrome_profile(personal_chrome, "--no-sandbox")


@pytest.mark.skipif(os.name != "nt", reason="Windows Chrome profile location")
def test_missing_profile_is_reported_without_creating_an_empty_one(personal_chrome, monkeypatch):
    monkeypatch.setattr(chromeprofile.subprocess, "Popen", lambda *args: pytest.fail("Unexpected launch"))
    with pytest.raises(FileNotFoundError, match="profile"):
        chromeprofile.open_chrome_profile({**personal_chrome, "chrome_profile": "Profile 999"})
