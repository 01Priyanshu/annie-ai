"""Annie-specific voice/capture contracts, without a real mic or model download."""
import sys
import threading
from types import SimpleNamespace as NS
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient
from annie import annie_desktop as d
from annie import annie_voice, voice_id
from annie.server import annie_brain as brain, sentinel_mode


def test_annie_wake_phrases_and_ordinary_words():
    for words in ("Annie", "Hey Annie", "Anny, open Chrome", "hey Anne, pause"):
        assert d._WAKE_ANY.search(words)
    for words in ("any questions", "the iron throne", "ultraviolet light", "open Chrome"):
        assert not d._WAKE_ANY.search(words)
    assert d._WAKE_PREFIX.sub("", "Hey Annie, open Chrome") == "open Chrome"
    assert d._DEFAULTS["follow_up_s"] == 0
    assert d._DEFAULTS["mic"] == ""


def test_default_headset_is_used_without_a_brand_pin(monkeypatch):
    devices = [dict(name="Laptop microphone", max_input_channels=1, hostapi=0),
               dict(name="Headset Hands-Free", max_input_channels=1, hostapi=0)]
    fake = NS(default=NS(device=(1, 2), hostapi=0), query_devices=lambda n=None: devices if n is None else devices[n], query_hostapis=lambda: [dict(name="MME")])
    monkeypatch.setitem(sys.modules, "sounddevice", fake)
    assert d.pick_mic("") == 1
    fake.default.device = (0, 2)
    assert d.pick_mic("") == 0


def test_changed_default_reopens_before_reading_old_stream(monkeypatch):
    ears = d.Ears(NS(s={"mic": ""}, mouth=NS(), hud_listening=False))
    ears.device = 1
    monkeypatch.setattr(d, "pick_mic", lambda _: 2)
    stream = NS(read=lambda _: (_ for _ in ()).throw(AssertionError("read stale device")))
    ears._loop(stream, None, None)


def test_name_only_wake_does_not_end_at_first_short_pause(monkeypatch):
    now = [100.0]
    frames = [np.zeros((d.CHUNK, 1), np.int16) for _ in range(25)]
    frames += [np.full((d.CHUNK, 1), 1800, np.int16) for _ in range(12)]
    frames += [np.zeros((d.CHUNK, 1), np.int16) for _ in range(30)]
    def read(_):
        now[0] += 0.08
        return frames.pop(0), False
    monkeypatch.setattr(d.time, "time", lambda: now[0])
    monkeypatch.setattr(d, "owner_voice", lambda _: True)
    asked = []
    class Thread:
        def __init__(self, target, args, **kwargs): self.target, self.args = target, args
        def start(self): self.target(*self.args)
    monkeypatch.setattr(d.threading, "Thread", Thread)
    app = NS(s={"pause_s": 1.8}, mouth=NS(echo=lambda _: False), brain=NS(ask=asked.append), set_state=lambda _: None)
    ears = d.Ears(app)
    stt = NS(transcribe=lambda audio, **kwargs: ([NS(text="Hey Annie, open Chrome")], None))
    ears._hear(NS(read=read), stt, [np.ones(d.CHUNK, np.int16)], 80, True)
    assert asked == ["open Chrome"]
    assert now[0] >= 104


def test_owner_service_failure_cannot_authorize_a_command(monkeypatch):
    monkeypatch.setattr(d.httpx, "post", lambda *a, **kw: (_ for _ in ()).throw(OSError("down")))
    monkeypatch.setattr(voice_id, "is_owner", lambda _: True)
    assert d.owner_voice(np.ones(16000, np.float32)) is False


def test_missing_and_unknown_owner_are_rejected(monkeypatch):
    app = FastAPI(); app.include_router(brain.annie_router)
    client = TestClient(app, base_url="http://127.0.0.1")
    monkeypatch.setattr(voice_id, "active", lambda: False)
    result = client.post("/v1/annie/voice/check", content=np.zeros(16000, np.int16).tobytes()).json()
    assert result["owner"] is False and result["setup_required"] is True
    monkeypatch.setattr(voice_id, "active", lambda: True)
    monkeypatch.setattr(voice_id, "score", lambda _: None)
    assert client.post("/v1/annie/voice/check", content=np.ones(16000, np.int16).tobytes()).json()["owner"] is False


def test_local_provider_gets_an_actual_ollama_model(monkeypatch):
    monkeypatch.setenv("ANNIE_PROVIDER", "custom")
    monkeypatch.setenv("ANNIE_API_BASE", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("ANNIE_BRAIN_MODEL", "qwen3:4b-instruct")
    url, _, model = brain._endpoint("annie-free")
    assert url == "http://127.0.0.1:11434/v1/chat/completions"
    assert model == "qwen3:4b-instruct"


def test_piper_speech_stays_local_and_decodes_wav(monkeypatch):
    class Voice:
        @staticmethod
        def load(path): return Voice()
        def synthesize_wav(self, text, out):
            out.setnchannels(1); out.setsampwidth(2); out.setframerate(22050)
            out.writeframes(np.full(100, 16000, np.int16).tobytes())
    monkeypatch.setitem(sys.modules, "piper", NS(PiperVoice=Voice))
    monkeypatch.setenv("ANNIE_PIPER_MODEL", "female.onnx")
    monkeypatch.setenv("ANNIE_ALLOW_ONLINE_VOICE", "0")
    monkeypatch.setattr(annie_voice, "_PIPER", None)
    audio, rate = annie_voice.synth("Hello")
    assert rate == 22050 and len(audio) == 100
    assert 0.48 < audio[0] < 0.50


def test_orb_only_even_when_an_old_look_file_requests_humanoid(tmp_path, monkeypatch):
    monkeypatch.setattr(sentinel_mode, "_FILE", tmp_path / "look.json")
    sentinel_mode.set_look("humanoid")
    assert sentinel_mode.look() == "orb"
    assert "orb" in sentinel_mode.run("sentinel_mode", {"on": True}, "")


def test_loopback_ollama_provider_is_reported_as_local(monkeypatch):
    monkeypatch.setenv("ANNIE_PROVIDER", "custom")
    monkeypatch.setenv("ANNIE_API_BASE", "http://127.0.0.1:11434/v1")
    got = brain.brain_mode({"direct": True, "local": [brain.LOCAL_MODEL], "routed": None})
    assert got["mode"] == "local"
    assert got["provider"] == "Ollama"
