"""Verified volume and mute changes on the current Windows default output."""
from __future__ import annotations

import sys


def adjust_endpoint(endpoint, action: str, level: int | None = None) -> str:
    if action not in {"up", "down", "set", "mute", "unmute"}:
        raise ValueError("Choose up, down, set, mute or unmute")
    if action in {"mute", "unmute"}:
        endpoint.SetMute(1 if action == "mute" else 0, None)
        return "Output is muted." if endpoint.GetMute() else "Output is unmuted."
    if action == "set" and level is None:
        raise ValueError("Choose a volume from 0 to 100")
    current = float(endpoint.GetMasterVolumeLevelScalar())
    target = float(level) / 100 if action == "set" else current + (0.1 if action == "up" else -0.1)
    target = max(0.0, min(1.0, target))
    endpoint.SetMasterVolumeLevelScalar(target, None)
    if target > 0 and action in {"set", "up"}:
        endpoint.SetMute(0, None)
    actual = round(float(endpoint.GetMasterVolumeLevelScalar()) * 100)
    return f"Output volume is now {actual} percent."


def change_volume(action: str, level: int | None = None) -> str:
    if sys.platform != "win32":
        return "Output volume control is currently supported on Windows."
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()
    try:
        device = AudioUtilities.GetSpeakers()
        if device is None:
            return "No default audio output is available."
        try:
            return adjust_endpoint(device.EndpointVolume, action, level)
        finally:
            del device
    finally:
        comtypes.CoUninitialize()
