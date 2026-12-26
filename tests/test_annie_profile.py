"""Check the effective Annie identity and local desktop profile without devices/models."""
from pathlib import Path

import yaml

from annie_core.config import apply_persona, merge
from annie_core.persona import load_persona

ROOT = Path(__file__).resolve().parent.parent


def effective_profile():
    config = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    merge(config, yaml.safe_load((ROOT / "profiles" / "annie.yaml").read_text(encoding="utf-8")))
    apply_persona(config, ROOT / "persona.yaml")
    return config


def test_annie_name_reaches_prompt_and_wake_detector():
    cfg = effective_profile()
    persona = load_persona(ROOT / "persona.yaml")
    assert cfg["assistant"]["name"] == "Annie"
    assert cfg["assistant"]["user_name"] == "Priyanshu"
    phrases = cfg["wake_word"]["phrase"].split("|")
    assert phrases[0] == "Hey Annie"
    assert "Annie" in phrases
    assert "You are Annie" in persona.prompt("Priyanshu")


def test_local_profile_does_not_enable_cloud_chat_or_photo_calls():
    cfg = effective_profile()
    assert cfg["brain"]["chat"] is False
    assert cfg["brain"]["cloud"] is False
    assert cfg["vision"]["cloud"] is False
    assert cfg["safety"]["confirm_risky"] is True


def test_legacy_profile_disables_3d_and_retains_owner_voice_controls():
    cfg = effective_profile()
    assert cfg["avatar"]["enabled"] is False
    assert cfg["avatar"]["renderer"] == "vrm"
    assert cfg["audio"]["conversation_s"] == 0
    assert cfg["audio"]["follow_up"] is False
    assert cfg["audio"]["require_owner"] is True
    assert cfg["audio"]["startup_greeting"] is False
    assert cfg["audio"]["proactive_speech"] is False
    assert cfg["initiative"]["enabled"] is False
    assert cfg["screen_time"]["enabled"] is False
    assert cfg["league"]["enabled"] is False
    assert cfg["audio"]["stream_replies"] is True
    assert cfg["audio"]["barge_in"] is True
    assert cfg["audio"]["input_device"] is None
    assert cfg["audio"]["output_device"] is None
    assert "female" in cfg["tts"]["piper_voice"]
