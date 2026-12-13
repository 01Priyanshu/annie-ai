# Annie setup and troubleshooting

Start with [README.md](README.md). This edition uses its own `hey-annie-full` folder and Python environment.

## Before setup

- Windows 10/11, Python 3.10–3.12, Git, Node.js LTS, and Ollama.
- At least 16 GB RAM is a useful starting point; Priyanshu reports 24 GB. CPU, GPU memory and other apps determine actual performance.
- Allow at least 15 GB free disk for the base setup, plus additional space for optional voice models and caches.
- Run `nvidia-smi` to check an NVIDIA GPU. Its video memory is separate from system RAM. The expressive CUDA voice environment needs compatible NVIDIA hardware; female Piper speech works on the CPU.

## First setup

```powershell
cd $env:USERPROFILE
git clone https://github.com/01Priyanshu/hey-annie-full.git
cd hey-annie-full
powershell -ExecutionPolicy Bypass -File .\setup_annie.ps1
```

Setup keeps existing `personal.yaml`, downloads dependencies/models, builds Annie's female character if absent, rebuilds the dashboard and creates shortcuts. It configures Ollama Flash Attention and q8_0 KV caching as user environment variables; restart an already-running Ollama when prompted. Docker search is optional.

The avatar builder downloads public VRoid samples and applies Annie's chestnut hair, clean blue-and-cream jacket, blue skirt and ice-blue headphones. Her rig, expression shapes, speech animation and gestures stay available. Privately supplied avatar or hairstyle files are optional. The dashboard portraits use Annie's own vector design.

## Audio and everyday use

```powershell
.\annie.bat --list-devices
.\annie.bat --enroll-voice
.\start_annie.bat
```

The starting profile uses Nirvana Crystl input **2** and output **5** from the supplied device list. Recheck them and edit `audio.input_device` / `audio.output_device` in `personal.yaml` if needed. Enroll your own voice for conversation mode and identity checks.

Say “Hey Annie”, listen for the chime, then ask your full question. Conversation mode listens for follow-ups for 20 seconds. Say “stop” to interrupt. Close the dashboard to leave the companion running; use **Quit Annie** in the tray to stop it completely.

Open the **Annie** shortcut after future restarts. For a diagnostic console use `.\annie.bat`; for typed chat use `.\annie.bat --text`. The older starter's voice flags do not apply to this engine.

## Female voice

The base setup downloads the local **HFC female Piper** voice. The profile retains the optional Qwen engine, which falls back to Piper while its separate environment/reference clips are unavailable.

Set `tts.engine: piper` in `personal.yaml` to use the female voice directly, or `tts.engine: kokoro` for the supported female `af_heart` voice. These voices use the main environment.

Expressive Qwen speech is optional: after checking the GPU, use `scripts/setup_voice.ps1` (requires `uv`) and configure selected synthetic reference clips plus `texts.json` under `models/voice/annie/`. Reference clips and the separate `.venv-voice` environment are not included in a Git clone. Choosing or generating those clips is a separate voice-design step.

## Updating the character

If already installed, stop Annie, update with `git pull`, and set these fields in `personal.yaml`:

```yaml
avatar:
  enabled: true
  renderer: vrm
  model: avatar/annie.vrm
  hair: long
```

Then rebuild:

```powershell
.\.venv\Scripts\python -m annie.avatar --build
cd dashboard
npm run build
cd ..
.\start_annie.bat
```

Generated models stay outside Git. A failed rebuild keeps the previous working character.

## Scope and credits

Native microphone output, GPU speed and desktop windows need testing on the target laptop. Optional integrations, Android/watch apps and remote pairing need separate configuration. The full native desktop application currently targets Windows; a complete macOS port is additional work.

Keep credentials, voice enrollment and personal data private. Risky-action confirmations stay enabled. See [CREDITS.md](CREDITS.md) and [LICENSE](LICENSE) for author and model attribution.
