"""Additional, tested Annie changes to the pinned orb runtime."""
from pathlib import Path
import re


def customize(target: Path, root: Path):
    def change(name, old, new, required=True):
        path = target / name
        text = path.read_text(encoding="utf-8")
        if required and old not in text:
            raise RuntimeError(f"Expected source text missing: {name}: {old[:60]}")
        path.write_text(text.replace(old, new), encoding="utf-8")
    change("pyproject.toml", 'readme = "README.md"', 'readme = "UPSTREAM.md"')
    change("frontend/vite.config.ts", "'.openjarvis'", "'.annie-orb'")
    change("frontend/vite.config.ts", "'openjarvis'", "'annie-orb'")
    change("src/annie/first_run.py", 'DEFAULT_LOCAL_MODEL = "qwen3.5:2b"', 'DEFAULT_LOCAL_MODEL = "qwen3:4b-instruct"')
    change("src/annie/server/annie_brain.py", '    base, key_name, default = PROVIDERS[name]', '    base, key_name, default = PROVIDERS[name]\n    if name == "custom" and not default:\n        default = os.environ.get("ANNIE_BRAIN_MODEL", "qwen3:4b-instruct")')
    desktop = "src/annie/annie_desktop.py"
    change(desktop, '        while not self.restart.is_set():\n            if not s["mic"] and pick_mic("") != getattr(self, "device", None):\n                log.info("Default microphone changed; reopening capture")\n                return', '        next_device_check = 0.0\n        while not self.restart.is_set():\n            if not s["mic"] and time.monotonic() >= next_device_check:\n                next_device_check = time.monotonic() + 2.0\n                if pick_mic("") != getattr(self, "device", None):\n                    log.info("Default microphone changed; reopening capture")\n                    return')
    change(desktop, '            self._sapi = comtypes.client.CreateObject("SAPI.SpVoice")', '''            self._sapi = comtypes.client.CreateObject("SAPI.SpVoice")
            for token in self._sapi.GetVoices():
                try:
                    if token.GetAttribute("Gender").lower() == "female":
                        self._sapi.Voice = token
                        break
                except Exception:
                    continue''')
    page = "frontend/src/pages/AnniePage.tsx"
    change(page, "ears: 'whisper' | 'whisper'", "ears: 'browser' | 'whisper'")
    change(page, "  ears: 'browser',", "  ears: 'whisper',")
    change(page, "${v === 'humanoid'}", "${false}")
    change(page, '// wake word needed again after 30 s of quiet', '// every new request needs the wake word')
    # No humanoid iframe, model downloads, or switch in Annie's orb-only app.
    sentinel = "src/annie/server/sentinel_mode.py"
    path = target / sentinel
    text = path.read_text(encoding="utf-8")
    start, end = text.index('def look() -> str:'), text.index('\ndef set_look', text.index('def look() -> str:'))
    text = text[:start] + 'def look() -> str:\n    return "orb"\n\n' + text[end:]
    text = text.replace('json.dumps({"look": value})', 'json.dumps({"look": "orb"})')
    text = text.replace('return "Switching to my humanoid form." if on else "Back to the orb."', 'return "Annie uses the orb interface."')
    path.write_text(text, encoding="utf-8")
    # A transport/model failure must not turn owner verification into permission.
    check = "frontend/src/lib/voiceCheck.ts"
    change(check, 'const OWNER: Verdict = { owner: true, short: false };', 'const OWNER: Verdict = { owner: false, short: false };')
    change(check, 'owner: d.owner !== false', 'owner: d.owner === true')
    change(check, '// A hung server must not hang the reply: give up and fail open', '// A hung server must not authorize a voice command: fail closed')
    # Do not claim the fork was independently created from scratch.
    change("src/annie/server/annie_brain.py", 'an Artificial Intelligence created by your creator', 'your personal AI assistant', required=False)
    # Avoid a male English browser voice if Piper is unavailable in the HUD.
    change(page, "voices.find((v) => /en-GB/i.test(v.lang) && /Natural/i.test(v.name))", "voices.find((v) => /^en/i.test(v.lang) && /Aria|Jenny|Zira|female/i.test(v.name))")
    change("pyproject.toml", '    "openwakeword>=0.6",\n', '')
    change("pyproject.toml", '    "piper-tts>=1.3",', '    "piper-tts>=1.3",\n    "scipy>=1.11",')
    change(desktop, '(annie|anny|anni|any|anne|andy)', '(annie|anny|anni|anne|andy)')
    change(desktop, 'self._hear(stream, stt, frames, noise, wake_word=True)', 'self._hear(stream, stt, frames, noise, wake_word=True, command_started=bool(_WAKE_PREFIX.sub("", heard).strip(" .,!?:;")))')
    change(desktop, 'def _hear(self, stream, stt, frames, noise, wake_word: bool) -> None:', 'def _hear(self, stream, stt, frames, noise, wake_word: bool, command_started: bool = False) -> None:')
    change(desktop, '        voiced = bool(frames)', '        voiced = bool(frames) and (not wake_word or command_started)')
    voice_tests = target / "frontend/src/lib/voiceCheck.test.ts"
    tests = voice_tests.read_text(encoding="utf-8")
    tests = tests.replace("gives up on a hung server and fails open", "gives up on a hung server and fails closed").replace("fails open when the check itself breaks", "fails closed when the check itself breaks")
    tests = tests.replace('expect(await checkNoAudio()).toEqual(OWNER);', 'expect(await checkNoAudio()).toEqual({ owner: false, short: false });')
    tests = tests.replace('expect(await checkOwnerPcm(new Int16Array(16000), 16000)).toEqual(OWNER);\n  });\n});', 'expect(await checkOwnerPcm(new Int16Array(16000), 16000)).toEqual({ owner: false, short: false });\n  });\n});')
    voice_tests.write_text(tests, encoding="utf-8")
    change("frontend/src/lib/voiceCheck.ts", '    const d = await r.json();', '    const d = await r.json();\n    if (!pcm.length) return { owner: false, short: true };')
    change("frontend/src/lib/voiceCheck.test.ts", 'stubFetch({ owner: true, score: null }); // nothing pending: it passes\n    expect(await checkNoAudio()).toEqual({ owner: false, short: false });', 'stubFetch({ owner: true, score: null }); // no audio can never verify the owner\n    expect(await checkNoAudio()).toEqual({ owner: false, short: true });')
    change(desktop, '_WAKE_PREFIX.match("Altron.")', '_WAKE_PREFIX.match("Annie.")')
    change(page, '    else void startMic();', '    else {\n      awakeRef.current = Date.now() + 10000;\n      setAwakeUntil(awakeRef.current);\n      void startMic();\n    }')
    change(page, 'Annie (deep, metallic)', 'Annie (female, local Piper)')
    change(page, 'Annie is the deep metallic voice', 'Annie uses the local female Piper voice')
    change("src/annie/server/annie_brain.py", '    has_local = local is not None and has_model(local, LOCAL_MODEL)\n    if state["direct"]:', '    has_local = local is not None and has_model(local, LOCAL_MODEL)\n    if state["direct"] and os.environ.get("ANNIE_PROVIDER", "").strip().lower() == "custom":\n        from urllib.parse import urlparse\n        if urlparse(os.environ.get("ANNIE_API_BASE", "")).hostname in {"127.0.0.1", "localhost", "::1"}:\n            return {"mode": "local" if has_local else "none", "provider": "Ollama", "local_model": LOCAL_MODEL if has_local else None}\n    if state["direct"]:')
    # The base tests cover legacy permissive behavior; Annie tests owner-only behavior separately.
    # Keep these tests in the tree for upstream reference, without changing their security assertions.
    (target / "ANNIE_CHANGES.md").write_text('''# Annie-specific behavior

This is the OpenUltron engine customized for Annie. The original authors and licenses are retained.

- Orb UI and Pilot mode; no humanoid/VRM renderer is started.
- Local female Piper speech, with Windows female speech fallback. Online speech requires explicit opt-in.
- “Annie” / “Hey Annie” wake phrases, quieter capture thresholds, longer pause allowance and no automatic follow-up window.
- Current system default microphone, periodically checked while idle.
- Spoken commands require an enrolled owner. Missing enrollment, unknown identity or an owner-check error rejects the command. Use Settings → Your voice on first launch.
- Ollama qwen3:4b-instruct by default; no cloud key is needed. Pilot can use this local model, but its reliability and speed must be tested on the target Windows device. Vision features require a vision-capable model or explicit provider setup.
- Old Annie code and local data remain available through start_annie_legacy.bat. No old credentials, histories or voiceprints are automatically transferred to this separate runtime.
''', encoding="utf-8")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    customize(root / "orb_runtime", root)
