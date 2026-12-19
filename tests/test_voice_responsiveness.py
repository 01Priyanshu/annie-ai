from concurrent.futures import Future
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

from annie_core import listen
from annie_core.audio import FRAME, NoiseFloor


def test_quiet_command_continues_while_draft_transcription_runs(monkeypatch):
    class PendingDraft(Future):
        def result(self, timeout=None):
            raise AssertionError("A brief pause must not block microphone reads")

    class DraftPool:
        def __init__(self):
            self.calls = 0

        def submit(self, transcribe, audio):
            self.calls += 1
            if self.calls == 1:
                return PendingDraft()
            done = Future()
            done.set_result(transcribe(audio))
            return done

    class FakeMic:
        sample_rate = 16000

        def __init__(self):
            levels = [200] * 10 + [10] * 14 + [240] * 8 + [10] * 30
            self.frames = iter(np.full(FRAME, level, dtype=np.int16) for level in levels)

        def read(self, timeout):
            return next(self.frames)

    def transcribe(audio):
        assert np.count_nonzero(audio > 230 / 32768.0) == 8 * FRAME
        return "Search for the weather forecast."

    monkeypatch.setattr(listen, "_pool", DraftPool())
    assert listen.listen_for_command(
        FakeMic(), NoiseFloor(25), transcribe, sensitivity=2.2, min_rms=160.0,
        silence_s=0.9, early_s=0.55, max_silence_s=1.8,
    ) == "Search for the weather forecast."


def test_optional_models_do_not_block_warming_the_reply_model():
    from annie_core.main import check_models

    cfg = SimpleNamespace(
        llm=SimpleNamespace(host="localhost", fast_model="chat:4b", planner_model="plan:8b"),
        get=lambda key, default: {"model": "vision:4b"},
    )
    assert check_models(SimpleNamespace(available_models=lambda: ["chat:4b"]), cfg)
    assert not check_models(SimpleNamespace(available_models=lambda: ["plan:8b"]), cfg)


def test_voice_settings_update_preserves_preferences_and_is_safe_to_repeat(tmp_path):
    from scripts.apply_annie_voice_tuning import apply_voice_tuning

    root = Path(__file__).resolve().parents[1]
    (tmp_path / "profiles").mkdir()
    (tmp_path / "profiles" / "annie.yaml").write_bytes((root / "profiles" / "annie.yaml").read_bytes())
    personal = tmp_path / "personal.yaml"
    original = b"audio:\n  input_device: 4\n  require_owner: true\nassistant:\n  user_name: Custom\n"
    personal.write_bytes(original)
    apply_voice_tuning(tmp_path)
    cfg = yaml.safe_load(personal.read_bytes())
    assert cfg["audio"]["input_device"] == 4
    assert cfg["audio"]["require_owner"] is True
    assert cfg["assistant"]["user_name"] == "Custom"
    assert cfg["audio"]["chime"] is False
    assert cfg["wake_word"]["sherpa"]["single_word_threshold"] < 0.12
    backups = tmp_path / "data" / "config-backups"
    assert [path.read_bytes() for path in backups.glob("*.yaml")] == [original]
    apply_voice_tuning(tmp_path)
    assert len(list(backups.glob("*.yaml"))) == 1
