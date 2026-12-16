"""Regression checks for real video targets, direct routing, and verified playback."""
import asyncio
from types import SimpleNamespace as NS

import pytest

from annie_core import mediacommands as media
from annie_core.agent import Agent
from annie_core.tools.registry import ToolRegistry


@pytest.mark.parametrize("said,expected", [
    ("Can you open Chrome and play Tarak Mehta Ka Ulta Jasmah?", ("play_youtube", {"query": "Tarak Mehta Ka Ulta Jasmah"})),
    ("Hey Annie, please play relaxing music on YouTube.", ("play_youtube", {"query": "relaxing music"})),
    ("Annie, resume the video", ("youtube_playback", {"action": "play"})),
    ("Can you play? It's not playing.", ("youtube_playback", {"action": "play"})),
    ("Pause YouTube", ("youtube_playback", {"action": "pause"})),
    ("Play music on Spotify", None),
    ("Play chess", None),
    ("Explain how videos play", None),
])
def test_media_route(said, expected):
    assert media.media_route(said) == expected


def test_phone_requests_do_not_control_laptop():
    assert media.media_route("Play a video", origin="phone") is None


@pytest.mark.parametrize("url,expected", [
    ("https://www.youtube.com/watch?v=abcdefghijk&list=PL123", "https://www.youtube.com/watch?v=abcdefghijk&autoplay=1"),
    ("https://youtu.be/abcdefghijk", "https://www.youtube.com/watch?v=abcdefghijk&autoplay=1"),
    ("https://www.youtube.com/results?search_query=show", None),
    ("https://www.youtube.com/playlist?list=PL123", None),
    ("https://youtube.com.evil.example/watch?v=abcdefghijk", None),
    ("https://www.youtube.com/watch?v=short", None),
])
def test_only_direct_videos_are_playback_targets(url, expected):
    assert media.video_url(url) == expected


@pytest.fixture
def media_context(monkeypatch):
    queries, launches = [], []
    results = [NS(title="Episodes", url="https://www.youtube.com/playlist?list=PL123"),
               NS(title="A full episode - YouTube", url="https://www.youtube.com/watch?v=abcdefghijk")]
    def search(query, n):
        queries.append(query)
        return results
    ctx = NS(cfg={"browser": {"chrome_profile": "Profile 3"}}, web=NS(search=search))
    reg = ToolRegistry(ctx)
    media.register(reg)
    monkeypatch.setattr("annie_core.chromeprofile.open_chrome_profile", lambda cfg, url: launches.append((cfg, url)) or True)
    return ctx, reg, queries, launches, results


def test_play_opens_watch_page_and_only_reports_verified_state(media_context, monkeypatch):
    ctx, reg, queries, launches, _ = media_context
    checked = []
    def verify(title, action="play", url=""):
        checked.append((title, action))
        return "A full episode"
    monkeypatch.setattr(media, "chrome_playback", verify)
    assert reg.run("play_youtube", {"query": "Tarak Mehta Ka Ulta Jasmah"}) == "Playing A full episode."
    assert "full episode site:youtube.com/watch" in queries[0]
    assert launches[0][0]["chrome_profile"] == "Profile 3"
    assert launches[0][1].endswith("v=abcdefghijk&autoplay=1")
    assert checked == [("A full episode", "play")]
    assert ctx.youtube_target["title"] == "A full episode"


def test_unverified_playback_never_becomes_a_success_claim(media_context, monkeypatch):
    _, reg, _, _, _ = media_context
    monkeypatch.setattr(media, "chrome_playback", lambda *a: None)
    result = reg.run("play_youtube", {"query": "show"})
    assert "couldn't confirm playback" in result
    assert not result.startswith("Playing")


def test_playlist_only_results_do_not_launch_or_claim_playback(media_context, monkeypatch):
    _, reg, _, launches, results = media_context
    results.pop()
    monkeypatch.setattr(media, "chrome_playback", lambda *a: pytest.fail("No video to check"))
    assert "couldn't find a direct video" in reg.run("play_youtube", {"query": "show"})
    assert launches == []


def test_clear_media_request_never_waits_for_language_model(media_context, monkeypatch):
    _, reg, _, _, _ = media_context
    monkeypatch.setattr("annie_core.agent.current_origin", lambda: "voice")
    monkeypatch.setattr(media, "chrome_playback", lambda *a: "A full episode")
    class NoModel:
        think = False
        def chat(self, *args, **kwargs):
            pytest.fail("A clear play request must execute, not generate a promise")
    def unnecessary_context(*args):
        pytest.fail("Direct media commands must not wait for memory retrieval or chat hints")
    agent = Agent(NoModel(), reg, "fast", "planner", name="Annie",
                  recall=unnecessary_context, notes=unnecessary_context)
    assert agent.handle("Can you open Chrome and play a full episode?") == "Playing A full episode."
    assert agent.last_tools == ["play_youtube"]


class Session:
    def __init__(self, app="chrome.exe", title="A full episode", accepts=True):
        self.source_app_user_model_id = app
        self.title, self.accepts, self.status = title, accepts, 5
        self.calls = []
    async def try_get_media_properties_async(self):
        return NS(title=self.title)
    def get_playback_info(self):
        return NS(playback_status=self.status)
    async def try_play_async(self):
        self.calls.append("play")
        if self.accepts:
            self.status = 4
        return True  # Even an accepted request must be followed by a real status check.
    async def try_pause_async(self):
        self.calls.append("pause")
        if self.accepts:
            self.status = 5
        return True


@pytest.mark.parametrize("accepts,expected", [(True, "A full episode"), (False, None)])
def test_control_checks_state_after_play_request(accepts, expected, monkeypatch):
    session = Session(accepts=accepts)
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [session])
    assert asyncio.run(media._control_sessions(manager, "A full episode", "play", attempts=2)) == expected
    assert session.calls == ["play"]


def test_other_apps_and_different_videos_are_never_controlled(monkeypatch):
    other_app = Session(app="Spotify.exe")
    other_video = Session(title="An unrelated video")
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [other_app, other_video])
    assert asyncio.run(media._control_sessions(manager, "A full episode", "play", attempts=1)) is None
    assert other_app.calls == other_video.calls == []


def test_autoplay_fallback_targets_the_requested_video(monkeypatch):
    clicked = []
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    monkeypatch.setattr(media, "_click_play", clicked.append)
    url = "https://www.youtube.com/watch?v=abcdefghijk&autoplay=1"
    manager = NS(get_sessions=lambda: [])
    assert asyncio.run(media._control_sessions(manager, "A full episode", "play", attempts=4, url=url)) is None
    assert clicked == [url]


def test_invalid_video_cannot_launch_a_windows_button_action(monkeypatch):
    import subprocess
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: pytest.fail("Invalid video URL must not launch PowerShell"))
    media._click_play("https://youtube.com.evil.example/watch?v=abcdefghijk")


def test_known_url_without_a_title_cannot_verify_another_chrome_video(monkeypatch):
    session = Session()
    session.status = 4
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [session])
    assert asyncio.run(media._control_sessions(manager, "", "play", attempts=1,
        url="https://www.youtube.com/watch?v=abcdefghijk")) is None
    assert session.calls == []


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows PowerShell syntax check")
def test_play_button_script_parses_in_windows_powershell(monkeypatch):
    import base64
    import os
    import subprocess
    original_run = subprocess.run
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda args, **kwargs: calls.append((args, kwargs)))
    media._click_play("https://www.youtube.com/watch?v=abcdefghijk&autoplay=1")
    args, kwargs = calls[0]
    assert kwargs["env"]["ANNIE_VIDEO_ID"] == "abcdefghijk"
    assert kwargs["timeout"] == 3
    script = base64.b64decode(args[-1]).decode("utf-16-le")
    assert "InvokePattern" in script
    # Parse the real script without executing its desktop actions on the CI runner.
    parser = "$tokens=$null; $errors=$null; $text=[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($env:ANNIE_TEST_SCRIPT)); $null=[System.Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors); if($errors.Count){$errors | ForEach-Object {Write-Output $_.Message}; exit 1}"
    result = original_run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", parser],
                          env=dict(os.environ, ANNIE_TEST_SCRIPT=args[-1]), capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
