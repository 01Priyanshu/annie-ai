# Annie orb desktop

This edition uses OpenUltron's actual engine and orb HUD, customized for Annie. It includes Pilot computer control, app/media commands, a transcript, settings and approval prompts. It replaces the active 3D character interface. OpenUltron and OpenJarvis authorship and license notices are retained under `orb_runtime/`.

## Windows update

Quit the old Annie from its tray before updating. Do not run both engines together.

1. In PowerShell, open the existing project folder and run `git pull --ff-only`. Stop if Git reports an error.
2. Install Node.js 24 LTS (or 22.22+), then open a new PowerShell window. Python 3.12 is supported.
3. Run `powershell -ExecutionPolicy Bypass -File .\setup_annie_orb.ps1`.
4. Keep Ollama running with the existing `qwen3:4b-instruct` model, then run `.\start_annie.bat`.
5. Complete the new voice enrollment in the orb window's first-run tour or Settings → Your voice. The old voiceprint is not automatically reused across the different recognition engines.

Say **Annie** or **Hey Annie**. The orb changes to listening; then speak normally. A name-only wake allows time for the question. One request is followed by standby; automatic follow-ups are disabled. Click the orb or press Space in its window to talk without relying on wake recognition. Use the mic toggle to pause hands-free listening.

The app follows the system default microphone. Select your preferred Windows input/output before starting; idle listening checks for default-input changes. Voice identity must be positively verified for spoken commands. Missing enrollment or identity-check failure rejects commands rather than accepting background audio.

Piper's female English voice is reused/downloaded locally by setup. Wake and speech recognition use local Whisper models on the CPU; the first start may download them. Chat and Pilot use local Ollama by default. Webcam/screen vision needs a vision-capable model or an explicitly configured provider. No cloud credential is required for the default setup.

Pilot operates real Windows controls. It retains upstream confirmation gates and emergency stops: press Esc twice or move the mouse to take over. Local model accuracy, headset quality and real Windows actions still need testing on the target laptop; a successful build does not prove every app can be controlled.

## State and recovery

The new Python environment is `orb_runtime/.venv`; frontend packages are under `orb_runtime/frontend/node_modules`. Neither is committed. The existing `.venv`, `data`, model files, credentials and chat history remain untouched. The new runtime uses `%USERPROFILE%\.annie-orb` for its own state and logs. No histories, keys or voiceprints are silently transferred.

Run `start_annie_legacy.bat` to recover the old engine after quitting the orb edition. Original source is also retained in Git history.

## Development

The pinned upstream revision and modifications are recorded in `orb_runtime/UPSTREAM.md` and `orb_runtime/ANNIE_CHANGES.md`. `scripts/build_annie_orb_runtime.py` and `scripts/annie_orb_customization.py` reproduce the source import in a clean checkout. Keep `orb_runtime/LICENSE` and `orb_runtime/NOTICE` with redistribution.
