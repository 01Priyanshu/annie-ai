"""Owner-only hearing and controls for manually opened Chrome media."""
import asyncio
from types import SimpleNamespace as NS

import numpy as np
import pytest

from annie_core.voicegate import command_voice_allowed
from annie_core.soundcontrol import adjust_endpoint
from annie_core import mediacommands as media
from annie_core.tools.registry import ToolRegistry


@pytest.mark.parametrize("owner,expected", [(True, True), (False, False), (None, False)])
def test_strict_owner_gate_does_not_accept_unknown_or_background_voice(owner, expected):
    vid = NS(is_owner=lambda audio: owner, in_conversation=lambda audio: True)
    assert command_voice_allowed(vid, np.ones(16000), require_owner=True) is expected


@pytest.mark.parametrize("vid,audio", [(None, np.ones(16000)), (NS(), None)])
def test_missing_owner_evidence_cannot_enable_voice_commands(vid, audio):
    assert command_voice_allowed(vid, audio, require_owner=True) is False


def test_failed_voice_check_is_silent_and_closed():
    def failed(audio):
        raise RuntimeError("extractor unavailable")
    assert command_voice_allowed(NS(is_owner=failed), np.ones(16000), True) is False


def test_relaxed_legacy_mode_still_accepts_unknown_when_explicitly_selected():
    assert command_voice_allowed(NS(in_conversation=lambda audio: None), np.ones(16000), False)


def test_continuous_background_audio_returns_to_wake_without_transcription():
    from annie_core.listen import listen_for_command, FRAME
    class Mic:
        sample_rate = 16000
        count = 0
        def read(self, timeout):
            self.count += 1
            return np.full(FRAME, 2000, dtype=np.int16)
    mic = Mic()
    checked = []
    def reject(audio):
        checked.append(len(audio))
        return False
    result = listen_for_command(mic, NS(level=100),
        lambda audio: pytest.fail("A rejected background speaker must never reach transcription"),
        max_record_s=45, validate_speaker=reject, speaker_check_s=1.5)
    assert result == ""
    assert len(checked) == 1
    assert mic.count * FRAME / mic.sample_rate < 3


def test_owner_recording_continues_after_early_speaker_check():
    from annie_core.listen import listen_for_command, FRAME
    class Mic:
        sample_rate = 16000
        count = 0
        def read(self, timeout):
            self.count += 1
            return np.full(FRAME, 2000 if self.count <= 25 else 0, dtype=np.int16)
    checked = []
    text = listen_for_command(Mic(), NS(level=100), lambda audio: "Pause the video",
        validate_speaker=lambda audio: checked.append(len(audio)) or True,
        speaker_check_s=1.5, max_record_s=8)
    assert text == "Pause the video"
    assert len(checked) == 1


@pytest.mark.parametrize("as_media,expected", [(True, ["stop"]), (False, [None])])
def test_stop_can_pause_media_without_changing_legacy_cancellation(as_media, expected):
    from annie_core.main import converse
    calls = []
    converse("stop", lambda text: calls.append(text), lambda: pytest.fail("Unexpected follow-up"),
             follow_up=False, bare_stop_is_command=as_media)
    assert calls == expected


@pytest.mark.parametrize("said,expected", [
    ("Annie, stop", ("youtube_playback", {"action": "pause"})),
    ("Can you play the video?", ("youtube_playback", {"action": "play"})),
    ("Hey Annie, increase the volume", ("media_volume", {"action": "up"})),
    ("Please decrease video volume", ("media_volume", {"action": "down"})),
    ("Turn the volume down", ("media_volume", {"action": "down"})),
    ("Set volume to 40 percent", ("media_volume", {"action": "set", "level": 40})),
    ("Volume 25%", ("media_volume", {"action": "set", "level": 25})),
    ("Mute the video", ("media_volume", {"action": "mute"})),
    ("Unmute", ("media_volume", {"action": "unmute"})),
])
def test_media_and_volume_phrases(said, expected):
    assert media.media_route(said) == expected


class Session:
    def __init__(self, title, app="chrome.exe", status=4):
        self.title, self.source_app_user_model_id, self.status = title, app, status
        self.calls = []
    async def try_get_media_properties_async(self):
        return NS(title=self.title)
    def get_playback_info(self):
        return NS(playback_status=self.status)
    async def try_play_async(self):
        self.calls.append("play")
        self.status = 4
        return True
    async def try_pause_async(self):
        self.calls.append("pause")
        self.status = 5
        return True


def test_pause_targets_current_manually_opened_chrome_video(monkeypatch):
    old, current = Session("An old requested episode"), Session("A video opened manually")
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [old, current], get_current_session=lambda: current)
    result = asyncio.run(media._control_sessions(manager, "", "pause", attempts=2))
    assert result == "A video opened manually"
    assert current.calls == ["pause"]
    assert old.calls == []


def test_resume_chooses_only_chrome_even_if_another_app_is_current(monkeypatch):
    spotify, chrome = Session("Music", app="Spotify.exe"), Session("Manual video", status=5)
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [spotify, chrome], get_current_session=lambda: spotify)
    assert asyncio.run(media._control_sessions(manager, "", "play", attempts=2)) == "Manual video"
    assert spotify.calls == []
    assert chrome.calls == ["play"]


def test_ambiguous_chrome_sessions_are_not_all_started(monkeypatch):
    first, second = Session("One", status=5), Session("Two", status=5)
    async def no_wait(_):
        pass
    monkeypatch.setattr(media.asyncio, "sleep", no_wait)
    manager = NS(get_sessions=lambda: [first, second], get_current_session=lambda: None)
    assert asyncio.run(media._control_sessions(manager, "", "play", attempts=1)) is None
    assert first.calls == second.calls == []


def test_stale_previous_video_does_not_override_current_playback(monkeypatch):
    calls = []
    def playback(title, action):
        calls.append((title, action))
        return "New manually opened video"
    monkeypatch.setattr(media, "chrome_playback", playback)
    ctx = NS(cfg={}, youtube_target={"title": "Old requested video", "url": "https://www.youtube.com/watch?v=abcdefghijk"})
    reg = ToolRegistry(ctx)
    media.register(reg)
    assert reg.run("youtube_playback", {"action": "pause"}) == "Paused New manually opened video."
    assert calls == [("", "pause")]


class Endpoint:
    def __init__(self, volume=0.5, muted=False):
        self.volume, self.muted = volume, muted
    def GetMasterVolumeLevelScalar(self):
        return self.volume
    def SetMasterVolumeLevelScalar(self, value, context):
        self.volume = value
    def GetMute(self):
        return self.muted
    def SetMute(self, value, context):
        self.muted = bool(value)


@pytest.mark.parametrize("action,start,level,expected", [
    ("up", 0.5, None, 60), ("down", 0.5, None, 40),
    ("up", 0.98, None, 100), ("down", 0.02, None, 0),
    ("set", 0.5, 25, 25), ("set", 0.5, 999, 100),
])
def test_volume_is_bounded_and_read_back(action, start, level, expected):
    endpoint = Endpoint(start)
    assert adjust_endpoint(endpoint, action, level) == f"Output volume is now {expected} percent."
    assert round(endpoint.volume * 100) == expected


def test_mute_and_unmute_are_idempotent():
    endpoint = Endpoint()
    for _ in range(2):
        assert adjust_endpoint(endpoint, "mute") == "Output is muted."
        assert endpoint.muted
    for _ in range(2):
        assert adjust_endpoint(endpoint, "unmute") == "Output is unmuted."
        assert not endpoint.muted


def test_volume_up_unmutes_the_output():
    endpoint = Endpoint(muted=True)
    adjust_endpoint(endpoint, "up")
    assert not endpoint.muted


def test_direct_volume_command_never_calls_the_language_model(monkeypatch):
    from annie_core.agent import Agent
    calls = []
    monkeypatch.setattr("annie_core.agent.current_origin", lambda: "voice")
    monkeypatch.setattr("annie_core.soundcontrol.change_volume", lambda action, level=None: calls.append((action, level)) or "Volume changed.")
    reg = ToolRegistry(NS(cfg={}))
    media.register(reg)
    class NoModel:
        think = False
        def chat(self, *a, **kw):
            pytest.fail("Direct media controls must bypass the language model")
    agent = Agent(NoModel(), reg, "fast", "planner", name="Annie")
    assert agent.handle("Can you increase the volume?") == "Volume changed."
    assert calls == [("up", None)]
