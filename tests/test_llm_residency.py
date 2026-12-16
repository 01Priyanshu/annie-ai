"""Slow, valid inference must not cause automatic reloads when stability is requested."""
import pytest

from annie_core import llm


@pytest.mark.parametrize("reload_slow,yielding", [(False, False), (True, True)])
def test_normal_low_end_gpu_or_intentional_cpu_use_does_not_reload(monkeypatch, reload_slow, yielding):
    client = llm.OllamaClient("http://localhost:11434", reload_slow=reload_slow)
    client.yield_gpu = lambda: yielding

    def unexpected_thread(*args, **kwargs):
        pytest.fail("A valid slow reply must not trigger a reload thread in this mode")

    monkeypatch.setattr(llm.threading, "Thread", unexpected_thread)
    timing = {"prompt_eval_count": 3500, "prompt_eval_duration": 10_000_000_000}
    for _ in range(3):
        client._check_speed("qwen3:4b-instruct", timing)
    assert client._reloaded == {}


def test_speed_reload_remains_available_when_explicitly_enabled(monkeypatch):
    client = llm.OllamaClient("http://localhost:11434", reload_slow=True)
    calls = []
    monkeypatch.setattr(client, "unload", lambda model: calls.append(("unload", model)))
    monkeypatch.setattr(client, "preload", lambda model: calls.append(("preload", model)))

    class Thread:
        def __init__(self, target, **kwargs):
            self.target = target

        def start(self):
            self.target()

    monkeypatch.setattr(llm.threading, "Thread", Thread)
    timing = {"prompt_eval_count": 3500, "prompt_eval_duration": 10_000_000_000}
    client._check_speed("qwen3:4b-instruct", timing)
    assert calls == []
    client._check_speed("qwen3:4b-instruct", timing)
    assert calls == [("unload", "qwen3:4b-instruct"), ("preload", "qwen3:4b-instruct")]
