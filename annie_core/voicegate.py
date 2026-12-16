"""Decide whether a microphone recording may become a command."""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)


def command_voice_allowed(voice_id, audio, require_owner: bool = False) -> bool:
    """Strict mode requires positive owner evidence; unknown never means permission.

    This gate must run before transcription, chat publication, backchannels or actions.
    The legacy relaxed policy is retained only when strict owner mode is disabled.
    """
    if voice_id is None or audio is None:
        return not require_owner
    try:
        owner = voice_id.is_owner(audio) if require_owner else voice_id.in_conversation(audio)
    except Exception as exc:
        log.warning("voice check failed: %s", exc)
        return not require_owner
    accepted = owner is True if require_owner else owner is not False
    if not accepted:
        log.info("ignored microphone audio: enrolled owner not positively recognised")
    return accepted
