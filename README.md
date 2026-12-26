# Annie

Annie is Priyanshu Patra’s desktop voice assistant, now using the **OpenUltron engine, red orb interface and Pilot computer-control mode**. The active interface has no 3D character.

## Install the orb edition on Windows

Quit the old Annie from its tray. Update this repository with `git pull --ff-only` and stop if Git reports an error. Install **Node.js 24 LTS** (or 22.22+) and **Python 3.12**, then open a new PowerShell window in the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_annie_orb.ps1
.\start_annie.bat
```

Keep Ollama running with `qwen3:4b-instruct`. On first launch, complete the voice enrollment tour or open **Settings → Your voice**. The new engine uses a separate voice profile; spoken commands wait for a positive owner match.

Say **Annie** or **Hey Annie**, wait for the orb’s listening state, then give a command. You can also click the orb or press Space in the window. Automatic follow-up listening is off. The microphone follows Windows’ current default input rather than a particular headset.

- The actual OpenUltron orb, transcript, settings, Pilot engine and app/media tools.
- Local Whisper wake and speech recognition, local female Piper replies and local Ollama chat by default.
- Approval gates and emergency stops from the base engine. Press Esc twice or move the mouse to take over from Pilot.
- Separate runtime/environment; existing Annie data, models and the old environment are preserved. Quit the orb edition and use `start_annie_legacy.bat` if you need the previous engine.

See **[ANNIE_ORB.md](ANNIE_ORB.md)** for requirements, setup, privacy and limits. Windows microphone quality and actual app-control performance still need verification on the target laptop. The default chat model does not provide image understanding; vision requires additional explicit model/provider setup. This desktop integration does not claim a completed Android or macOS release.

## Source and development

This is a customized derivative of **[OpenUltron](https://github.com/codeWithNitish01/OpenUltron)**, which is based on **[OpenJarvis](https://github.com/open-jarvis/OpenJarvis)**. Priyanshu maintains Annie’s branding, voice defaults and integration. The pinned revision and changes are documented in [orb_runtime/UPSTREAM.md](orb_runtime/UPSTREAM.md); original Apache notices remain in [orb_runtime/LICENSE](orb_runtime/LICENSE) and [orb_runtime/NOTICE](orb_runtime/NOTICE).

The old implementation remains under its existing [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md); [ANNIE_LEGACY.md](ANNIE_LEGACY.md) documents that version. No claim of independent authorship is made for imported code.

Runtime checks run in `orb_runtime` with its own environment. The original Python/dashboard checks continue to cover the legacy engine separately. Downloaded models, runtime state and credentials are excluded from Git.
