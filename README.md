# Hey Annie

Annie is Priyanshu's local desktop voice companion: a cute female anime character with chestnut hair, a soft blue-and-cream outfit, and ice-blue cat-ear headphones.

Say **“Hey Annie”**, wait for the listening chime, and speak naturally. Annie can talk back, remember things you ask her to save, help with laptop tasks, and stay around for follow-up questions. Her native desktop avatar has facial expressions, lip sync, gestures, and an always-on-top transparent window.

## Start on Windows

Install Python 3.10–3.12, Git, Node.js LTS, and Ollama. Start Ollama before launching Annie. An NVIDIA GPU helps local AI speed; the female Piper voice works on the CPU. Expressive Qwen speech requires separate GPU setup.

```powershell
cd $env:USERPROFILE
git clone https://github.com/01Priyanshu/hey-annie-full.git
cd hey-annie-full
powershell -ExecutionPolicy Bypass -File .\setup_annie.ps1
```

Setup downloads dependencies and public model samples, builds Annie's character and interface, and creates **Annie** desktop and Start Menu shortcuts. It takes time and several GB of disk space. See [ANNIE.md](ANNIE.md) for hardware and voice details.

```powershell
.\annie.bat --list-devices
.\annie.bat --enroll-voice
.\start_annie.bat
```

After the first setup, open the **Annie** shortcut or run `start_annie.bat`. Her companion process stays in the tray when the dashboard closes; choose **Quit Annie** to stop it.

## Your settings

Setup creates ignored `personal.yaml` from [profiles/annie.yaml](profiles/annie.yaml). It starts with local AI, microphone **2**, output **5** from Priyanshu's Nirvana Crystl device list, a 20-second conversation window, spoken replies, interruption support, and confirmation for risky actions. Device indices can change; check them on your laptop.

Annie's female character is built locally as `dashboard/public/avatar/annie.vrm`. To rebuild after a design update:

```powershell
.\.venv\Scripts\python -m annie.avatar --build
cd dashboard
npm run build
cd ..
```

## More features

- Memory, diary, reminders, study sessions, and proactive check-ins.
- Laptop tools, web search, notes, course documents, and optional integrations.
- Local speech recognition, wake detection, streamed replies, and conversation follow-ups.
- Optional phone/watch sources, requiring separate building and pairing.

Claude chat and cloud vision are off in this profile. Services such as weather/search use the internet when requested. Integrations need their own setup and device validation. The native application currently targets **Windows**; the complete desktop experience has not been ported to macOS.

## Development and credits

Run `python -m pytest -q` for the Python suite and `npm run build` inside `dashboard` for the interface. The interface portraits are Annie's own lightweight vector artwork; the desktop character retains a VRM skeleton and expression shapes.

Original author and model credits are preserved in [CREDITS.md](CREDITS.md). The [LICENSE](LICENSE) remains unchanged. Personal data, credentials, downloaded models, and generated avatars stay out of Git.
