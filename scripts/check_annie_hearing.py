r"""Compare microphone input, local transcription and wake detection on the same sample.
Audio stays in memory. Run after quitting Annie: .venv\Scripts\python scripts/check_annie_hearing.py
"""
from pathlib import Path
import sys
import socket
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import sounddevice as sd

from annie_core.audio import FRAME, Microphone
from annie_core.config import load_config
from annie_core.stt import SpeechToText
from annie_core.wakeword import SherpaKeywordDetector, hearing_test_settings


def capture(mic, seconds, instruction):
    print(instruction, flush=True)
    mic.flush()
    end = time.monotonic() + seconds
    next_level = time.monotonic() + 2
    frames = []
    while time.monotonic() < end:
        frame = mic.read(timeout=0.25)
        if frame is not None:
            frames.append(frame)
        if time.monotonic() >= next_level:
            print(f"  Microphone level: {mic.take_level_dbfs():.0f} dBFS", flush=True)
            next_level = time.monotonic() + 2
    return frames


def detections(detector, frames):
    detector.reset()
    # Supply a quiet tail so the final phrase can finish decoding.
    tail = [np.zeros(FRAME, dtype=np.int16) for _ in range(12)]
    return sum(bool(detector.process(frame)) for frame in [*frames, *tail])


def main():
    cfg = load_config()
    dashboard = cfg.get("dashboard", {}) or {}
    try:
        connection = socket.create_connection((dashboard.get("host", "127.0.0.1"), int(dashboard.get("port", 8765))), timeout=0.3)
    except OSError:
        pass
    else:
        connection.close()
        print("Annie's dashboard port is still open. Quit Annie from her tray, close her windows, then run this test again.", flush=True)
        return 1
    mic_info = sd.query_devices(cfg.audio.input_device, "input")
    print("Microphone:", mic_info["name"], flush=True)
    print("Wake phrases:", cfg.wake_word.phrase.replace("|", " / "), flush=True)
    print("Keep other audio quiet. Audio is processed locally and is not saved.", flush=True)
    mic = Microphone(cfg.audio.sample_rate, cfg.audio.input_device)
    mic.start()
    try:
        quiet = capture(mic, 3, "Stay silent for 3 seconds...")
        speech = capture(mic, 12, 'NOW say "Hey Annie" four times in your normal voice, with pauses.')
    finally:
        mic.stop()
    if not speech:
        print("No microphone frames arrived. Check the Windows input device.")
        return 1
    audio = np.concatenate(speech).astype(np.float32) / 32768.0
    level = 20 * np.log10(max(float(np.sqrt(np.mean(audio * audio))), 1e-9))
    print(f"Captured {len(audio) / 16000:.1f} seconds; average level {level:.0f} dBFS.", flush=True)
    peak = float(np.max(np.abs(audio)))
    clipped = float(np.mean(np.abs(audio) >= 32760 / 32768)) * 100
    print(f"Peak level {20 * np.log10(max(peak, 1e-9)):.0f} dBFS; clipped samples {clipped:.2f}%.", flush=True)
    w = cfg.wake_word
    s = w.get("sherpa", {}) or {}
    keywords = ROOT / "data" / "wake_keywords.txt"
    original = keywords.read_bytes() if keywords.exists() else None
    print("Testing keyword settings on the same recorded audio...", flush=True)
    try:
        for label, setting in hearing_test_settings(s):
            detector = SherpaKeywordDetector(w.phrase, s.get("model_dir", "models/kws/gigaspeech-3.3M"),
                cooldown_s=0, streams=s.get("streams", 4), max_gain=s.get("max_gain", 16.0), **setting)
            false_hits = detections(detector, quiet)
            hits = detections(detector, speech)
            print(f"  {label}: phrase threshold={setting['threshold']}, boost={setting['boost']}; "
                  f"name threshold={setting['single_word_threshold']}, name boost={setting['single_word_boost']}; "
                  f"paths={setting['max_active_paths']}; spoken detections={hits}, quiet detections={false_hits}", flush=True)
    finally:
        if original is None:
            keywords.unlink(missing_ok=True)
        else:
            keywords.write_bytes(original)
    try:
        from annie_core.voiceid import VoiceID
        v = cfg.get("voice_id", {}) or {}
        vid = VoiceID(v.get("model", "models/voiceid/eres2net_en_voxceleb.onnx"),
                      v.get("profile", "data/voice_profile.npy"), v.get("threshold", 0.42))
        score = vid.score(audio)
        if score is None:
            print("Voice ID: no usable enrolled-owner comparison. Run annie.bat --enroll-voice if needed.", flush=True)
        else:
            print(f"Voice ID on this sample: {score:.2f}; owner threshold={vid.threshold:.2f}.", flush=True)
    except Exception as exc:
        print(f"Voice ID comparison unavailable: {exc}", flush=True)
    print("Transcribing the sample with local Whisper...", flush=True)
    stt = SpeechToText(cfg.stt.model, "cpu", "int8", cpu_threads=cfg.stt.get("cpu_threads", 0))
    print("Whisper heard:", repr(stt.transcribe(audio)), flush=True)
    print("Finished. No settings were changed. Paste this output into our chat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
