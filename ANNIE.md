# Annie — the full Sanae-based edition

This is Priyanshu's personalization of **Manas Khare's [Hey Sanae](https://github.com/ManasKhare3005/hey-sanae)**, imported with the original source history and LICENSE intact. The starting upstream commit is `14804db020ad342cf010550f44ab78eac0412f36`. The `sanae` Python package and existing asset paths are retained for compatibility; the persona and visible desktop name are Annie.

The upstream application includes the real transparent VRM desktop character, facial expressions and lip sync, conversation follow-ups, streamed spoken replies, interruption handling, memory/diary/initiative, laptop tools, reminders, calendar, course tools, Android and Wear OS sources. This configuration does not replace those components with the earlier independent Annie starter. Each integration still needs its own setup, assets, permissions and device validation.

## Current configuration

- Persona: **Annie**, wake phrase **Hey Annie**, user **Priyanshu**.
- Local inference: Claude chat/background cloud and cloud vision are off by default. The original optional Claude integrations remain in the source; enabling them is a separate choice. Web search/weather and configured integrations still use their respective services when invoked.
- The profile uses `qwen3:4b-instruct` with a 4096-token context. The upstream planner/background model is still `qwen3:8b`; actual speed depends on available hardware.
- Nirvana Crystl mic index **2** and headphone output index **5**, based on the supplied Windows device list. Indices can change when devices or host APIs change; check them locally.
- Original Sherpa wake detection, Whisper speech recognition, learned end-of-turn handling, spoken listening chime, 20-second conversation follow-ups, streaming speech and interruption support are retained.
- Original Qwen expressive voice is retained, with the female Piper HFC voice as fallback. Its separate environment and reference clips are not provided by a Git clone.
- The VRM avatar opens as a native transparent desktop window. The dashboard also has its own native desktop app. A browser is optional.
- Risky-action confirmation remains enabled. Start with your own fresh data and enroll your own voice ID.

The code has not yet been exercised on Priyanshu's actual Windows audio/GPU setup. Having the full source does not mean every integration is configured or tested on that computer. The original project is Windows-oriented. **This edition is not a completed macOS port.**

Validation in the Linux development environment: the dashboard production build passed; Python tests reported **571 passed, 8 skipped, 2 failed**. The same two failures reproduce in the untouched upstream commit: Windows case-insensitive game-path matching and off-screen avatar position checks. Annie's identity/local-profile tests pass. Windows microphone, GPU, native windows, model downloads and spoken output still need testing on the target laptop.

## Get this edition on Windows

Use a new folder; its Python environment and runtime differ from the earlier `hey-annie` starter.

```powershell
cd $env:USERPROFILE
git clone https://github.com/01Priyanshu/hey-annie-full.git
cd hey-annie-full
```

Prerequisites: Windows 10/11, Python 3.10–3.12, Git, Node.js LTS, and Ollama. Python 3.12.10 and Ollama are already installed on Priyanshu's machine. The upstream recommends an NVIDIA GPU with at least 4 GB VRAM, 16 GB RAM or more, and about 15 GB free disk. The reported 24 GB RAM is useful, but GPU capacity still needs checking before setting up the GPU-only expressive voice. Model/voice downloads can require more disk beyond the initial base setup.

## The 3D avatar and exact voice files

The public source does not contain the built VRM, selected Blender hairstyle/outfit files or acted Qwen voice recordings. For the exact current appearance and chosen voice, Manas can supply these runtime assets directly:

| Asset | Location in this copy |
| --- | --- |
| His selected built character | `dashboard/public/avatar/sanae.vrm` |
| Acted voice clips and `texts.json` | `models/voice/sanae/` |
| Saved hairstyles used when rebuilding | `models/hairstyles/` |

Copy only the intended avatar/voice assets; start with your own `data/`, voice enrollment and service credentials. If the built VRM is supplied before setup, the wrapper keeps it. Otherwise it runs the original `python -m sanae.avatar.lookalike` builder from the public VRoid samples. The generated base model may differ from Manas's latest private selection. Additional outfit/room assets, if used by his setup, also need their matching runtime files.

## Base setup

From this repository's folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_annie.ps1
```

This copies `profiles/annie.yaml` to ignored `personal.yaml` only when one does not already exist, runs the original setup to install packages/models/voice/runtime files, builds the avatar when absent, rebuilds the dashboard with the model, and creates **Annie** desktop and Start Menu shortcuts. It is rerunnable and keeps existing assets/profile. The original setup configures Ollama's Flash Attention and q8_0 KV cache as user environment variables; restart an already-running Ollama app when it asks. Docker search is optional, using the original fallback when unavailable.

This is a substantial one-time setup. Keep it running until it reports success; paste any failing step before proceeding.

## Enroll and start

```powershell
.\annie.bat --list-devices
.\annie.bat --enroll-voice
.\start_annie.bat
```

Edit `personal.yaml` if the current microphone/headphone indices differ. The voice enrollment is important for conversation mode and approvals. `start_annie.bat` opens the native desktop app; it starts the background companion if needed, including the avatar. Closing the dashboard window leaves the companion running in its tray, as upstream designed. Quit it from the tray to stop it fully.

For diagnostic console voice mode use `.\annie.bat`. For typed diagnostic mode use `.\annie.bat --text`. These are the original engine's modes; the older starter's `--voice --stt whisper --speech-pause` flags do not apply here.

## Expressive female voice

The original `tts.engine: qwen` requires a separate `.venv-voice`, GPU-compatible PyTorch and acted clips under `models/voice/sanae`. The base setup's female Piper voice is available while Qwen is unconfigured/loading or when it cannot use the GPU.

After confirming the GPU is suitable, follow the original optional setup:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup_voice.ps1
```

That script requires `uv` and installs a separate CUDA voice environment. The existing reference clips supplied by Manas preserve his chosen synthetic voice. If no clips are supplied, the original `scripts/make_voice.py` can generate new ones using its separate voice-design model; generated takes may sound different. Avoid regenerating over selected clips unless that is intended.

For a local voice that does not need the extra GPU voice environment, change `tts.engine` in ignored `personal.yaml` to `piper` (female HFC) or `kokoro` (female `af_heart`, already supported by the original setup). This does not change the avatar, conversation or tool engine.

## Attribution, privacy and updates

The upstream LICENSE and author attribution are preserved. This personalization does not grant new rights to third parties. Keep the repository private and obtain the author's written confirmation of the agreed reuse/sharing scope before redistributing it.

Personal data, credentials, generated models and selected assets stay ignored by Git. `profiles/annie.yaml` is a non-secret starting profile. Existing `personal.yaml` values override tracked defaults, so review them when copying a profile from another setup. The earlier independent `01Priyanshu/hey-annie` repository remains available as a separate project; its code/runtime is not mixed into this engine.

The original Android/watch apps remain in `android/`, but building, pairing, Tailscale and device-specific permissions are separate steps documented upstream. Mac support remains additional porting work because the original avatar, speech/device integration and laptop tools contain Windows-specific code.
