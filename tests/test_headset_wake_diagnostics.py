"""Headset diagnostics vary name settings independently and preserve live keywords."""
from pathlib import Path
from types import SimpleNamespace as NS
import importlib.util
import sys

import numpy as np
import pytest

from annie_core import wakeword


def test_comparisons_vary_the_single_name_and_decoder_without_mutating_config():
    config = {"threshold": 0.02, "boost": 6.0, "single_word_threshold": 0.12, "single_word_boost": 2.0}
    original = dict(config)
    variants = dict(wakeword.hearing_test_settings(config))
    assert variants["Current"]["single_word_threshold"] == 0.12
    assert variants["Name sensitive"]["single_word_threshold"] == 0.05
    assert variants["Name very sensitive"]["single_word_threshold"] == 0.02
    assert variants["Wider search"]["max_active_paths"] == 16
    assert variants["Wider search"]["single_word_threshold"] == 0.12
    assert variants["Wider search + name"]["single_word_threshold"] == 0.05
    assert config == original
    assert len({tuple(sorted(v.items())) for v in variants.values()}) == 5


@pytest.mark.parametrize("paths", [4, 16])
def test_search_width_is_passed_to_the_keyword_decoder(tmp_path, monkeypatch, paths):
    for name in ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx"):
        (tmp_path / name).touch()
    (tmp_path / "tokens.txt").write_text("HEY 0\nANNIE 1\n", encoding="utf-8")
    captured = []
    monkeypatch.setitem(sys.modules, "sentencepiece", NS(SentencePieceProcessor=lambda **kw:
        NS(encode=lambda text, out_type: text.split())))
    monkeypatch.setitem(sys.modules, "sherpa_onnx", NS(KeywordSpotter=lambda **kw: captured.append(kw) or NS()))
    keywords = tmp_path / "wake_keywords.txt"
    monkeypatch.setattr(wakeword, "resolve_path", lambda value: keywords if value == "data/wake_keywords.txt" else Path(value))
    wakeword.SherpaKeywordDetector("Hey Annie|Annie", str(tmp_path), max_active_paths=paths)
    assert captured[0]["max_active_paths"] == paths


@pytest.mark.parametrize("paths", [0, -1, 65])
def test_invalid_decoder_width_fails_before_loading_any_model(paths):
    with pytest.raises(ValueError, match="max_active_paths"):
        wakeword.SherpaKeywordDetector("Hey Annie", "unused", max_active_paths=paths)


def test_factory_forwards_configured_search_width(monkeypatch):
    seen = []
    wanted = NS()
    monkeypatch.setattr(wakeword, "SherpaKeywordDetector", lambda *a, **kw: seen.append(kw) or wanted)
    assert wakeword.make_detector({"engine": "sherpa", "phrase": "Hey Annie", "sherpa": {"max_active_paths": 16}}) is wanted
    assert seen == [{"max_active_paths": 16}]


def diagnostic_module(monkeypatch):
    # The test never opens a device, records speech or loads a model.
    monkeypatch.setitem(sys.modules, "sounddevice", NS(query_devices=lambda *a: pytest.fail("Unexpected microphone access")))
    path = Path(__file__).resolve().parents[1] / "scripts/check_annie_hearing.py"
    spec = importlib.util.spec_from_file_location("annie_headset_diagnostic", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_running_annie_blocks_the_diagnostic_before_microphone_access(monkeypatch, capsys):
    module = diagnostic_module(monkeypatch)
    monkeypatch.setattr(module, "load_config", lambda: {"dashboard": {}})
    closed = []
    monkeypatch.setattr(module.socket, "create_connection", lambda *a, **kw: NS(close=lambda: closed.append(True)))
    assert module.main() == 1
    assert closed == [True]
    assert "Quit Annie from her tray" in capsys.readouterr().out


@pytest.mark.parametrize("had_original", [True, False])
def test_failed_comparison_restores_the_live_keyword_file(tmp_path, monkeypatch, had_original):
    module = diagnostic_module(monkeypatch)
    keywords = tmp_path / "data/wake_keywords.txt"
    keywords.parent.mkdir()
    if had_original:
        keywords.write_bytes(b"original keywords")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    class Config(dict):
        __getattr__ = dict.__getitem__
    cfg = Config(audio=NS(input_device=None, sample_rate=16000),
                 wake_word=Config(phrase="Hey Annie", sherpa={}))
    monkeypatch.setattr(module, "load_config", lambda: cfg)
    def not_running(*a, **kw):
        raise OSError("not listening")
    monkeypatch.setattr(module.socket, "create_connection", not_running)
    monkeypatch.setattr(module.sd, "query_devices", lambda *a: {"name": "Test headset"})
    monkeypatch.setattr(module, "Microphone", lambda *a: NS(start=lambda: None, stop=lambda: None))
    monkeypatch.setattr(module, "capture", lambda *a: [np.ones(1280, dtype=np.int16)])
    def fail_decoder(*a, **kw):
        keywords.write_bytes(b"temporary diagnostic keywords")
        raise RuntimeError("decoder unavailable")
    monkeypatch.setattr(module, "SherpaKeywordDetector", fail_decoder)
    with pytest.raises(RuntimeError, match="decoder unavailable"):
        module.main()
    if had_original:
        assert keywords.read_bytes() == b"original keywords"
    else:
        assert not keywords.exists()
