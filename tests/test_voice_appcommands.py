"""App commands run a real tool, respect the target device, and report launcher failures."""
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from annie_core.appcommands import app_open_route
from annie_core.agent import Agent
from annie_core.tools.registry import ToolRegistry
from annie_core.tools import system
from annie_core import wakeword


@pytest.mark.parametrize("text,origin,expected", [
    ("Can you open WhatsApp?", "voice", ("open_app", {"name": "whatsapp"})),
    ("Can you open what sir?", "voice", ("open_app", {"name": "whatsapp"})),
    ("Open what sir on my phone", "voice", ("phone_open_app", {"name": "whatsapp"})),
    ("Can you open what sir?", "dashboard", None),
    ("Open what sir and message Mom", "voice", None),
    ("Can you open what?", "voice", None),
    ("Hey Annie, please open Chrome.", "voice", ("open_app", {"name": "chrome"})),
    ("Annie, could you launch the WhatsApp app on my laptop, please?", "voice", ("open_app", {"name": "whatsapp"})),
    ("Can you please open the Word, sir?", "voice", ("open_app", {"name": "word"})),
    ("Open Whats App for me.", "voice", ("open_app", {"name": "whatsapp"})),
    ("Open WhatsApp on my phone", "voice", ("phone_open_app", {"name": "whatsapp"})),
    ("Open Chrome", "phone", ("phone_open_app", {"name": "chrome"})),
    ("Open Chrome on my laptop", "phone", ("open_app", {"name": "chrome"})),
    ("Open WhatsApp and message Mom", "voice", None),
    ("Open my resume", "voice", None),
    ("Open youtube.com", "voice", None),
    ("Can you explain gradient descent", "voice", None),
])
def test_app_route_respects_device_and_leaves_other_requests_alone(text, origin, expected):
    assert app_open_route(text, origin=origin) == expected


def test_configured_app_alias_is_available_to_direct_routing():
    assert app_open_route("Please start OBS Studio", {"OBS Studio": "obs.exe"}) == ("open_app", {"name": "obs studio"})


@pytest.mark.parametrize("text,expected_tool", [
    ("Can you open WhatsApp?", "open_app"),
    ("Can you open what sir?", "open_app"),
    ("Please open Chrome", "open_app"),
    ("Open WhatsApp on my phone", "phone_open_app"),
])
def test_agent_calls_launcher_instead_of_generating_a_promise(monkeypatch, text, expected_tool):
    monkeypatch.setattr("annie_core.agent.current_origin", lambda: "voice")
    calls = []
    reg = ToolRegistry(SimpleNamespace(cfg={"apps": {"whatsapp": "whatsapp:"}}))
    for tool_name in ("open_app", "phone_open_app"):
        def launch(name, selected=tool_name):
            calls.append((selected, name))
            return f"Launcher accepted {name}."
        reg.tool("Launch an app", params={"name": {"type": "string"}}, name=tool_name, direct=True)(launch)

    class NoModel:
        think = False
        def chat(self, *args, **kwargs):
            pytest.fail("A clear app request should execute its tool, not generate a promise")

    agent = Agent(NoModel(), reg, "fast", "planner", name="Annie")
    answer = agent.handle(text)
    assert calls == [(expected_tool, "chrome" if "Chrome" in text else "whatsapp")]
    assert answer.startswith("Launcher accepted")
    assert agent.last_tools == [expected_tool]


def test_missing_windows_handler_is_reported_instead_of_opened(monkeypatch):
    reg = ToolRegistry(SimpleNamespace(cfg={"apps": {"whatsapp": "whatsapp:"}}))
    system.register(reg)
    monkeypatch.setattr(system, "IS_WINDOWS", True)
    def missing_handler(target):
        raise OSError("No application is associated with this protocol")
    monkeypatch.setattr(system.os, "startfile", missing_handler, raising=False)
    result = reg.run("open_app", {"name": "whatsapp"})
    assert result.startswith("Error running open_app:")
    assert "Opened" not in result


def test_single_name_has_its_own_keyword_threshold(tmp_path, monkeypatch):
    for name in ("encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx"):
        (tmp_path / name).touch()
    (tmp_path / "tokens.txt").write_text("HEY 0\nANNIE 1\n", encoding="utf-8")
    monkeypatch.setitem(sys.modules, "sentencepiece", SimpleNamespace(
        SentencePieceProcessor=lambda **kw: SimpleNamespace(encode=lambda text, out_type: text.split())))
    monkeypatch.setitem(sys.modules, "sherpa_onnx", SimpleNamespace(KeywordSpotter=lambda **kw: SimpleNamespace()))
    keywords = tmp_path / "keywords.txt"
    monkeypatch.setattr(wakeword, "resolve_path", lambda value: keywords if value == "data/wake_keywords.txt" else Path(value))
    wakeword.SherpaKeywordDetector("Hey Annie|Annie", str(tmp_path), threshold=0.02, boost=6.0,
        single_word_threshold=0.12, single_word_boost=2.0)
    lines = keywords.read_text(encoding="utf-8").splitlines()
    assert lines[0].endswith(":6.0 #0.02 @HEY_ANNIE")
    assert lines[1].endswith(":2.0 #0.12 @ANNIE")

@pytest.mark.parametrize("owner", [True, False])
def test_initial_wake_command_is_gated_before_any_answer_or_action(owner):
    from annie_core.main import converse
    answered, heard = [], []
    def unexpected_listen():
        pytest.fail("Command mode must not record a follow-up")
    def respond(text):
        answered.append(text)
        return "Anything else?"
    count = converse("Open WhatsApp", respond, unexpected_listen, follow_up=False,
                     on_heard=heard.append, accept=lambda: owner, accept_first=True)
    assert count == (1 if owner else 0)
    assert answered == (["Open WhatsApp"] if owner else [])
    assert heard == answered


@pytest.mark.parametrize("phrase", ["Nothing, nothing, avoid.", "Stop talking!", "Cancel"])
def test_spoken_cancellation_does_not_become_an_app_or_search_request(phrase):
    from annie_core.main import converse
    calls = []
    count = converse(phrase, lambda text: calls.append(text), lambda: pytest.fail("Unexpected recording"),
                     follow_up=False, accept=lambda: True, accept_first=True)
    assert count == 0
    assert calls == [None]
