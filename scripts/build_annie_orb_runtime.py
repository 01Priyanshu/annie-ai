"""Build Annie's orb runtime from a pinned, Apache-licensed OpenUltron source tree.

Run in CI or with --source pointing to a local checkout. No credentials or user data
are read. Existing Annie code and local data are preserved as the legacy fallback.
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

UPSTREAM = "https://github.com/codeWithNitish01/OpenUltron.git"
REVISION = "3ba3c5e3034e8c1ba045b5493a69588c44396185"
ROOT = Path(__file__).resolve().parents[1]
SELECTED = {"src", "frontend", "tests", "scripts", "rust", "configs", "assets", "pyproject.toml", "uv.lock", "LICENSE", "NOTICE", ".gitignore", "REVIEW.md", "SECURITY.md", "SECURITY-ASSESSMENT.md"}


def brand(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Retain original legal notices and license verification implementation.
    return "".join(line if re.search(r"copyright|SPDX-License", line, re.I) else
        line.replace("ULTRON", "ANNIE").replace("Ultron", "Annie").replace("ultron", "annie")
        for line in text.splitlines(keepends=True))


def patch(base: Path, name: str, old: str, new: str, count: int = 1):
    path = base / name
    text = path.read_text(encoding="utf-8")
    if text.count(old) != count:
        raise RuntimeError(f"Pinned source changed: {name}, expected {count} match(es), got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def build(source: Path, root: Path = ROOT):
    head = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    if head != REVISION:
        raise RuntimeError(f"Expected upstream {REVISION}; got {head}")
    target = root / "orb_runtime"
    if target.exists():
        raise RuntimeError("orb_runtime already exists; use a clean checkout to regenerate")
    tracked = subprocess.check_output(["git", "-C", str(source), "ls-files", "-z"]).decode().split("\0")
    source_files = []
    for name in filter(None, tracked):
        rel = Path(name)
        if (rel.parts[0] not in SELECTED and name != "android/src-tauri/tauri.conf.json") or name.startswith("frontend/public/sentinel/") or name.endswith(".tsbuildinfo"):
            continue
        out = target / brand(name)
        source_files.append("orb_runtime/" + brand(name))
        out.parent.mkdir(parents=True, exist_ok=True)
        data = (source / name).read_bytes()
        if name in {"LICENSE", "NOTICE", "frontend/src/lib/license.ts", "frontend/src/lib/early.ts"}:
            out.write_bytes(data)
        else:
            try:
                out.write_text(brand(data.decode("utf-8")), encoding="utf-8")
            except UnicodeDecodeError:
                out.write_bytes(data)
    (target / "UPSTREAM.md").write_text(
        f"# Annie orb runtime\n\nBased on OpenUltron at `{REVISION}` ({UPSTREAM.removesuffix('.git')}).\n"
        "Customized and maintained for Annie by Priyanshu Patra. Original authorship and Apache notices remain in LICENSE and NOTICE.\n"
        "Modifications: Annie branding and wake phrase, orb-only UI, female speech, local-model defaults, quieter-voice capture, owner-only commands, and installation wrappers.\n", encoding="utf-8")
    # Separate state from both the old Annie installation and an unmodified upstream app.
    patch(target, "src/annie/core/paths.py", '_DEFAULT_DIR_NAME = ".openjarvis"', '_DEFAULT_DIR_NAME = ".annie-orb"')
    patch(target, "src/annie/core/paths.py", '_XDG_SUBDIR_NAME = "openjarvis"', '_XDG_SUBDIR_NAME = "annie-orb"')
    patch(target, "pyproject.toml", 'description = "Annie — personal AI assistant backend with composable intelligence primitives"', 'description = "Annie orb desktop assistant, based on OpenUltron and OpenJarvis"')
    patch(target, "pyproject.toml", 'annie-desktop = [', 'annie-desktop = [\n    "piper-tts>=1.3",')
    # No ready-made Annie wake model: use the base engine's local tiny-Whisper burst detector.
    desktop = "src/annie/annie_desktop.py"
    text = (target / desktop).read_text(encoding="utf-8")
    text = text.replace('"follow_up_s": 8', '"follow_up_s": 0').replace('"pause_s": 1.1', '"pause_s": 1.8')
    text = text.replace('"private_voice": False', '"private_voice": False')  # Piper stays local even in neural-voice mode.
    text = text.replace('_ANNIE = r"(annie|annies|iron ?tron|iron throne|ultran|ultrin|altron|alltron|all tron|ul tron|ultra on|ultraon|old ron|ultrón)"', '_ANNIE = r"(annie|anny|anni|any|anne|andy)"')
    text = text.replace('"Annie, bug bounty, recon, scope, findings, Telegram, Gmail, calendar, reminder, YouTube, Chrome."', '"Annie, Hey Annie, WhatsApp, Chrome, YouTube, volume, pause, resume, calendar, reminder."')
    text = text.replace('noise = 300.0', 'noise = 80.0')
    text = text.replace('max(noise * (6 if echoing else 3), 500)', 'max(noise * (6 if echoing else 2.0), 120)')
    text = text.replace('max(noise * 1.8, 250)', 'max(noise * 1.6, 80)').replace('noise * 2.5, 400', 'noise * 1.8, 100')
    # The name only starts capture. Positive owner evidence is required for the full command.
    text = text.replace('if _WAKE_ANY.search(heard) and voice_id.is_owner(audio):', 'if _WAKE_ANY.search(heard):')
    text = text.replace('self.app.mouth.say("Yes, sir?")', 'log.info("Wake heard; waiting for a full owner command")')
    text = text.replace('return r.json().get("owner") is not False', 'return r.json().get("owner") is True')
    text = text.replace('return voice_id.is_owner(audio)\n\n\n# -- voice out', 'return False  # No unchecked command when the owner-check service is down.\n\n\n# -- voice out')
    # Follow the current system default, including Bluetooth headset inputs. Never pin a brand.
    text = text.replace('and not _VIRTUAL.search(sd.query_devices(default)["name"])', 'and sd.query_devices(default)["max_input_channels"] > 0')
    # Reopen after the system default changes, rather than staying attached to unplugged headphones.
    text = text.replace('while not self.restart.is_set():\n            chunk = stream.read(CHUNK)[0][:, 0]', 'while not self.restart.is_set():\n            if not s["mic"] and pick_mic("") != getattr(self, "device", None):\n                log.info("Default microphone changed; reopening capture")\n                return\n            chunk = stream.read(CHUNK)[0][:, 0]')
    text = text.replace('dev = pick_mic(self.app.s["mic"])', 'dev = pick_mic(self.app.s["mic"])\n            self.device = dev')
    # Keep wake name checks audible to Whisper without changing the speaker identity model.
    text = text.replace('segs, _ = wake.transcribe(\n            audio,', 'peak = float(np.max(np.abs(audio))) if len(audio) else 0.0\n        audio = audio * min(12.0, 0.5 / max(peak, 0.001))\n        segs, _ = wake.transcribe(\n            audio,')
    (target / desktop).write_text(text, encoding="utf-8")
    # Use the existing local female Piper model when supplied by the installer.
    voice = "src/annie/annie_voice.py"
    patch(target, voice, '"en-US-ChristopherNeural"', '"en-US-AriaNeural"')
    patch(target, voice, '"-12Hz"', '"+0Hz"')
    patch(target, voice, '"-6%"', '"+0%"')
    patch(target, voice, 'os.environ.get("ANNIE_FX", "1")', 'os.environ.get("ANNIE_FX", "0")')
    patch(target, voice, '    import edge_tts\n    import soundfile as sf\n\n    async def grab()', '''    model = os.environ.get("ANNIE_PIPER_MODEL", "")
    if model:
        return _piper(text, model)
    if os.environ.get("ANNIE_ALLOW_ONLINE_VOICE", "0") != "1":
        raise RuntimeError("Install Annie's female Piper model or enable online voice explicitly")
    import edge_tts
    import soundfile as sf

    async def grab()''')
    with (target / voice).open("a", encoding="utf-8") as f:
        f.write('''\n\n_PIPER = None
_PIPER_PATH = None
_PIPER_LOCK = threading.Lock()

def _piper(text: str, path: str) -> tuple[np.ndarray, int]:
    """Offline female voice, serialized across desktop and HUD speech."""
    import wave
    from piper import PiperVoice
    global _PIPER, _PIPER_PATH
    with _PIPER_LOCK:
        if _PIPER is None or _PIPER_PATH != path:
            _PIPER = PiperVoice.load(path)
            _PIPER_PATH = path
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            _PIPER.synthesize_wav(text, out)
        buf.seek(0)
        with wave.open(buf, "rb") as wav:
            rate = wav.getframerate()
            samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype=np.int16)
        return samples.astype(np.float32) / 32768.0, rate
''')
    # Owner checks stay closed for missing profiles, short clips and errors. Enrollment is available in the HUD.
    brain = "src/annie/server/annie_brain.py"
    patch(target, brain, '    if not voice_id.active():\n        return {"owner": True, "score": None}', '    if not voice_id.active():\n        return {"owner": False, "score": None, "setup_required": True}')
    patch(target, brain, '    owner = score is None or score >= voice_id.THRESHOLD', '    owner = score is not None and score >= voice_id.THRESHOLD')
    patch(target, brain, 'os.environ.get("OMNIROUTE_LOCAL_FALLBACK", "qwen3.5:2b")', 'os.environ.get("OMNIROUTE_LOCAL_FALLBACK", "qwen3:4b-instruct")')
    patch(target, brain, '        "think": False,\n        "options": {', '        "think": False,\n        "keep_alive": "45m",\n        "options": {')
    # The actual upstream HUD: retain its orb, transcript, settings and Pilot integration.
    page = target / "frontend/src/pages/AnniePage.tsx"
    text = page.read_text(encoding="utf-8")
    text = text.replace("github.com/codeWithNitish01/OpenAnnie", "github.com/01Priyanshu/annie")
    text = text.replace("U·L·T·R·O·N", "A·N·N·I·E").replace("Open Annie · by Nitish", "Annie · Priyanshu Patra")
    text = text.replace("ears: 'browser'", "ears: 'whisper'", 1).replace("kokoroVoice: 'bm_george'", "kokoroVoice: 'af_heart'", 1)
    text = text.replace("wakeWord: false", "wakeWord: true", 1).replace("callMe: 'sir'", "callMe: 'Priyanshu'", 1)
    text = text.replace("const FOLLOW_UP_MS = 12000", "const FOLLOW_UP_MS = 0")
    text = re.sub(r'const FOLLOW_UP_MS = \d+;', 'const FOLLOW_UP_MS = 0;', text)
    text = text.replace("const [support, setSupport] = useState(() => !onPhone() && !sessionStorage.getItem('annie.support'));", "const [support, setSupport] = useState(false);")
    text = text.replace("/Ryan.*Natural|Thomas.*Natural/i", "/Aria.*Natural|Jenny.*Natural|Zira/i").replace("/George|Ryan/i", "/Aria|Jenny|Zira|female/i")
    text = text.replace("(annie|annies|ultran|altron|alltron|all tron|ul tron|ultra on)", "(annie|anny|anni|anne|andy)")
    text = text.replace("I am Annie, an Artificial Intelligence created by your creator.", "I am Annie, Priyanshu’s personal AI assistant.")
    text = text.replace("const [look, setLookState] = useState<Look>(onPhone() ? settings.look : 'orb');", "const [look, setLookState] = useState<Look>('orb');")
    text = text.replace("  const setLook = (v: Look) => {\n    setLookState(v);", "  const setLook = (_v: Look) => {\n    const v: Look = 'orb';\n    setLookState(v);")
    text = text.replace("setLookState(d.look);", "setLookState('orb');")
    text = text.replace('<option value="humanoid">Humanoid (Sentinel hologram, full screen)</option>', '')
    start = text.index('      {headKept.current && (')
    end = text.index('      <style>{CSS}</style>', start)
    text = text[:start] + text[end:]
    # The old model choice remains a combo name; the server's selected local model is configured by setup.
    page.write_text(text, encoding="utf-8")
    # Disable the legacy 3D startup in new profiles while preserving existing local data/settings files.
    profile = root / "profiles/annie.yaml"
    if profile.exists():
        s = profile.read_text(encoding="utf-8").replace('avatar:\n  enabled: true', 'avatar:\n  enabled: false')
        profile.write_text(s, encoding="utf-8")
    (target / "Start Annie.cmd").write_text('@echo off\nsetlocal\ncd /d "%~dp0"\nif not exist ".venv\\Scripts\\python.exe" (\n echo Run setup_annie_orb.ps1 from the repository folder first.\n pause\n exit /b 1\n)\nset "ANNIE_PIPER_MODEL=%~dp0..\\models\\piper\\en_US-hfc_female-medium.onnx"\n".venv\\Scripts\\python.exe" -m annie.launcher %*\nif errorlevel 1 pause\n', encoding="utf-8")
    old = root / "start_annie.bat"
    if not (root / "start_annie_legacy.bat").exists():
        shutil.copy2(old, root / "start_annie_legacy.bat")
    old.write_text('@echo off\nsetlocal\ncd /d "%~dp0"\ncall "orb_runtime\\Start Annie.cmd" %*\n', encoding="utf-8")
    (root / "annie.bat").write_text('@echo off\nsetlocal\ncd /d "%~dp0"\nif /I "%~1"=="--list-devices" (\n "orb_runtime\\.venv\\Scripts\\python.exe" -m sounddevice\n exit /b\n)\ncall "orb_runtime\\Start Annie.cmd" %*\n', encoding="utf-8")
    import runpy
    runpy.run_path(str(root / "scripts/annie_orb_customization.py"))["customize"](target, root)
    shutil.copy2(root / "scripts/orb_checks/test_annie_orb_custom.py", target / "tests/test_annie_orb_custom.py")
    source_files += ["orb_runtime/UPSTREAM.md", "orb_runtime/ANNIE_CHANGES.md", "orb_runtime/tests/test_annie_orb_custom.py", "orb_runtime/SOURCE_FILES.json"]
    (target / "SOURCE_FILES.json").write_text(json.dumps(sorted(source_files), indent=2), encoding="utf-8")
    print(f"Prepared {sum(p.is_file() for p in target.rglob('*'))} runtime files from {REVISION}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if args.source:
        build(args.source.resolve(), args.root.resolve())
    else:
        with tempfile.TemporaryDirectory(prefix="annie-upstream-") as temp:
            source = Path(temp) / "upstream"
            subprocess.run(["git", "clone", "--no-checkout", UPSTREAM, str(source)], check=True)
            subprocess.run(["git", "-C", str(source), "checkout", "--detach", REVISION], check=True)
            build(source, args.root.resolve())


if __name__ == "__main__":
    main()
