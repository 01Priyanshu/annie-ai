# Hey Annie

Maintained by **Priyanshu Patra** ([01Priyanshu](https://github.com/01Priyanshu)).

Annie is Priyanshu's local desktop voice companion: a cute female anime character with chestnut hair, a soft blue-and-cream outfit, and ice-blue cat-ear headphones.

Say **“Annie”** or **“Hey Annie”**, wait for the listening chime, and speak naturally. Annie answers one request, then returns to wake detection. Automatic follow-up recording and unsolicited chatter are off in the personal profile. Her native desktop avatar has facial expressions, lip sync, gestures, and an always-on-top transparent window.

## Red command desk

Annie’s desktop dashboard uses a charcoal, ember-red and warm-ivory design. The live status panel shows when she is waiting, listening, transcribing, thinking or speaking. The command desk has Listen once, pause/resume wake detection, Chrome, WhatsApp, video playback and volume controls. These buttons use Annie’s existing controls and command routes; results appear in the action log. Pausing wake detection does not disable the microphone hardware or cancel a request already running.

Choose **3D character** to display the existing local Annie model inside the dashboard, or **Portrait** for a lighter view. The choice is remembered on that device. The character view does not open a second microphone. It reports missing models, loading failures and timeouts with retry instructions; the separate floating avatar remains available.

To update an existing installation, quit Annie from her tray first, then run these from the project folder:

```powershell
git pull --ff-only
# Continue only if the pull succeeds.
npm.cmd --prefix .\dashboard ci
npm.cmd --prefix .\dashboard run build
.\start_annie.bat
```

If the character panel reports a missing model, run `.\.venv\Scripts\python -m annie.avatar --build`, rebuild the dashboard and restart Annie. Model files remain local and are not included in Git.

This update takes inspiration from voice command dashboards. It does not add OpenUltron’s Pilot engine, cloud router or Android application. Annie’s existing owner checks, approvals and default audio-device selection are unchanged.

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

Setup creates ignored `personal.yaml` from [profiles/annie.yaml](profiles/annie.yaml). It starts with local AI, the current Windows default microphone and output, spoken replies, interruption support, voice-owner checks, and confirmation for risky actions. Change Windows' default audio device when switching headphones. Website links use normal Chrome with Profile 3; configure browser.chrome_profile and browser.chrome_executable for another machine.

Annie's female character is built locally as `dashboard/public/avatar/annie.vrm`. To rebuild after a design update:

```powershell
.\.venv\Scripts\python -m annie.avatar --build
cd dashboard
npm run build
cd ..
```

## Update playback and mouth animation

Quit Annie from her tray and close her app/previous avatar window. Keep Ollama running. From the project folder (for example D:\hey-annie-full):

~~~powershell
git pull --ff-only
.\.venv\Scripts\python -m pip install "pycaw>=20260921"
npm.cmd --prefix .\dashboard ci
npm.cmd --prefix .\dashboard run build
.\start_annie.bat
~~~

Say "Annie", wait for the chime, then "Open Chrome and play Taarak Mehta Ka Ooltah Chashmah on YouTube". "Resume the video", "Pause the video" and "Stop" control the current Chrome media session, including a video opened manually after an earlier Annie request. "Increase the volume", "Decrease the volume", "Set volume to 40 percent", "Mute" and "Unmute" control the current Windows default output. These volume commands affect all sound on that output, including Annie. Clear app/media commands bypass language-model planning and conversational context retrieval. Video lookup still needs internet access.

Playback opens a direct watch link in your selected Chrome profile. Windows media controls check the matching video's playback state. If autoplay needs a click, Windows UI Automation attempts the Play button only in a Chrome window showing that exact video URL. Annie reports unconfirmed playback honestly; login prompts, unavailable videos, ads, localized controls or disabled Windows media integration can still need user interaction. Other apps and unrelated video titles are not playback targets.

With audio.require_owner enabled, a microphone recording needs a positive enrolled-owner match before Whisper transcription, chat publication, speech backchannels or commands. Unknown identity, a missing profile and voice-check errors are rejected silently. An early speaker check returns continuous background speech to wake detection promptly. Run annie.bat --enroll-voice if the local voice profile is missing. Automatic conversation follow-ups and proactive chatter remain off in the personal profile. Speaker recognition reduces background triggers; it is not acoustic echo cancellation or a guarantee against every recording.

The avatar follows the speech envelope and vowel shapes. VRoid mesh-level and primitive-level morph names are supported, and vowel weights are applied after expression updates. A speaking-stage fallback keeps her mouth moving if a speech-start event is missed. Rebuilding the dashboard is required after animation code changes; rebuilding the character model is unnecessary for this update.

## More features

- Memory, diary, reminders, study sessions, and proactive check-ins.
- Laptop tools, web search, notes, course documents, and optional integrations.
- Local speech recognition, wake detection, streamed replies, and conversation follow-ups.
- Optional phone/watch sources, requiring separate building and pairing.

Claude chat and cloud vision are off in this profile. Services such as weather/search use the internet when requested. Integrations need their own setup and device validation. The native application currently targets **Windows**; the complete desktop experience has not been ported to macOS.

## Development and credits

Run `python -m pytest -q` for the Python suite and `npm run build` inside `dashboard` for the interface. The interface portraits are Annie's own lightweight vector artwork; the desktop character retains a VRM skeleton and expression shapes.

Original author and model credits are preserved in [CREDITS.md](CREDITS.md). The [LICENSE](LICENSE) remains unchanged. Personal data, credentials, downloaded models, and generated avatars stay out of Git.
