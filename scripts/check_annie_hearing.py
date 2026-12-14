r"""Compare microphone input, local transcription and wake detection on the same sample.
Audio stays in memory. Run after quitting Annie: .venv\Scripts\python scripts/check_annie_hearing.py
"""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import sounddevice as sd

from sanae.audio import FRAME, Microphone
from sanae.config import load_config
from sanae.stt import SpeechToText
from sanae.wakeword import SherpaKeywordDetector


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
    w = cfg.wake_word
    s = w.get("sherpa", {}) or {}
    current = (float(s.get("threshold", 0.12)), float(s.get("boost", 2.0)))
    keywords = ROOT / "data" / "wake_keywords.txt"
    original = keywords.read_bytes() if keywords.exists() else None
    print("Testing keyword settings on the same recorded audio...", flush=True)
    try:
        for label, threshold, boost in [("Current", *current), ("Sensitive", 0.05, 4.0), ("Very sensitive", 0.02, 6.0)]:
            detector = SherpaKeywordDetector(w.phrase, s.get("model_dir", "models/kws/gigaspeech-3.3M"),
                threshold=threshold, boost=boost, cooldown_s=0,
                streams=s.get("streams", 4), max_gain=s.get("max_gain", 16.0),
                single_word_threshold=s.get("single_word_threshold"), single_word_boost=s.get("single_word_boost"))
            false_hits = detections(detector, quiet)
            hits = detections(detector, speech)
            print(f"  {label}: threshold={threshold}, boost={boost}; spoken detections={hits}, quiet detections={false_hits}", flush=True)
    finally:
        if original is None:
            keywords.unlink(missing_ok=True)
        else:
            keywords.write_bytes(original)
    print("Transcribing the sample with local Whisper...", flush=True)
    stt = SpeechToText(cfg.stt.model, "cpu", "int8", cpu_threads=cfg.stt.get("cpu_threads", 0))
    print("Whisper heard:", repr(stt.transcribe(audio)), flush=True)
    print("Finished. No settings were changed. Paste this output into our chat.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
