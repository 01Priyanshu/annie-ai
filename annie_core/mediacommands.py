"""Direct YouTube commands in the user's Chrome profile, with Windows playback checks."""
from __future__ import annotations

import asyncio
import difflib
import re
import sys
from urllib.parse import parse_qs, urlparse


def media_route(text: str, assistant_name: str = "Annie", origin: str = "voice"):
    """Only unambiguous laptop media requests bypass the language model."""
    if origin == "phone":
        return None
    text = text.strip().strip(" .!?")
    text = re.sub(r"^(?:hey\s+)?" + re.escape(assistant_name) + r"\b[, ]*", "", text, flags=re.I)
    text = re.sub(r"^(?:(?:can|could|would) you\s+)?(?:please\s+)?", "", text, flags=re.I)
    text = re.sub(r"^open (?:google )?chrome and (?:then )?", "", text, flags=re.I)
    text = re.sub(r"[, ]+please$", "", text, flags=re.I)
    if re.fullmatch(r"(?:increase|raise|turn up)(?: (?:the|system|video))? volume|(?:turn )?(?:the )?volume up|louder", text, re.I):
        return "media_volume", {"action": "up"}
    if re.fullmatch(r"(?:decrease|lower|reduce|turn down)(?: (?:the|system|video))? volume|(?:turn )?(?:the )?volume down|quieter", text, re.I):
        return "media_volume", {"action": "down"}
    level = re.fullmatch(r"(?:set |turn )?(?:the |system |video )?volume (?:to |at )?(\d{1,3})(?: ?(?:percent|%))?", text, re.I)
    if level:
        return "media_volume", {"action": "set", "level": max(0, min(100, int(level[1])))}
    mute = re.fullmatch(r"(mute|unmute)(?: (?:the )?(?:volume|audio|sound|video))?", text, re.I)
    if mute:
        return "media_volume", {"action": mute[1].lower()}
    if re.fullmatch(r"(?:pause|stop)(?: (?:the )?(?:video|playback|youtube))?", text, re.I):
        return "youtube_playback", {"action": "pause"}
    if re.fullmatch(r"(?:play|resume)(?: (?:the )?(?:video|playback|youtube|it|that))?(?:[?.!, ]+it'?s not playing)?", text, re.I):
        return "youtube_playback", {"action": "play"}
    match = re.fullmatch(r"play\s+(.+)", text, re.I)
    if not match:
        return None
    query = re.sub(r"\s+on youtube$", "", match[1], flags=re.I).strip()
    if (not query or re.search(r"\b(?:spotify|on my phone|and (?:send|delete|open|message))\b", query, re.I)
            or re.search(r"\b(?:game|football|chess|poker)\b", query, re.I)):
        return None
    return "play_youtube", {"query": query}


def video_url(value: str) -> str | None:
    """A watch URL only: never mistake a search page or playlist for a video."""
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"}:
        return None
    host = (parsed.hostname or "").lower()
    if host in {"youtube.com", "www.youtube.com", "m.youtube.com"} and parsed.path == "/watch":
        video = parse_qs(parsed.query).get("v", [""])[0]
    elif host == "youtu.be":
        video = parsed.path.strip("/")
    else:
        return None
    return f"https://www.youtube.com/watch?v={video}&autoplay=1" if re.fullmatch(r"[A-Za-z0-9_-]{11}", video) else None


def _words(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", value.lower()))


def same_title(actual: str, wanted: str) -> bool:
    a, b = _words(actual), _words(wanted)
    return bool(a and b and (a == b or (min(len(a), len(b)) >= 12 and (a in b or b in a))
                           or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8))


def _click_play(url: str) -> None:
    """Invoke only the Play button in a Chrome window showing this exact video ID.

    Windows UI Automation provides a real button action when autoplay needs an initial
    click. No global keys, browser debugging flags, cookies or extra browser profile.
    Playback is still verified independently through the Windows media session.
    """
    import base64
    import os
    import subprocess

    canonical = video_url(url)
    if not canonical or sys.platform != "win32":
        return
    video = parse_qs(urlparse(canonical).query)["v"][0]
    script = r'''
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$scope = [System.Windows.Automation.TreeScope]
$ae = [System.Windows.Automation.AutomationElement]
$edit = [System.Windows.Automation.PropertyCondition]::new($ae::ControlTypeProperty, [System.Windows.Automation.ControlType]::Edit)
$button = [System.Windows.Automation.PropertyCondition]::new($ae::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
foreach ($window in $root.FindAll($scope::Children, [System.Windows.Automation.Condition]::TrueCondition)) {
    try {
        if ((Get-Process -Id $window.Current.ProcessId -ErrorAction Stop).ProcessName -ne 'chrome') { continue }
        $correct = $false
        foreach ($field in $window.FindAll($scope::Descendants, $edit)) {
            try {
                $value = $field.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value
                if ($value -match '^(https?://)?(www\.)?youtube\.com/watch\?' -and $value -match ('[?&]v=' + $env:ANNIE_VIDEO_ID + '(&|$)')) { $correct = $true; break }
            } catch {}
        }
        if (-not $correct) { continue }
        foreach ($control in $window.FindAll($scope::Descendants, $button)) {
            if ($control.Current.Name -match '^(Play|Play video)( \(k\))?$' -and $control.Current.IsEnabled) {
                try {
                    $control.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
                    exit 0
                } catch {}
            }
        }
    } catch {}
}
'''
    env = dict(os.environ, ANNIE_VIDEO_ID=video)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    try:
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                       env=env, capture_output=True, timeout=3, creationflags=0x08000000, check=False)
    except (OSError, subprocess.TimeoutExpired):
        pass


async def _control_sessions(manager, title: str, action: str, attempts: int = 12, url: str = "") -> str | None:
    """Control a matching Chrome session, never a different app's music."""
    requested = set()
    for attempt in range(attempts):
        sessions = list(manager.get_sessions())
        if not title and not url:
            current = manager.get_current_session()
            chrome = [s for s in sessions if "chrome" in s.source_app_user_model_id.lower()]
            sessions = ([current] if current is not None and "chrome" in current.source_app_user_model_id.lower()
                        else chrome if len(chrome) == 1 else [])
        for session in sessions:
            if "chrome" not in session.source_app_user_model_id.lower():
                continue
            props = await session.try_get_media_properties_async()
            actual = (props.title or "").strip() if props else ""
            if not actual or (not title and url) or (title and not same_title(actual, title)):
                continue
            status = int(session.get_playback_info().playback_status)
            desired = 4 if action == "play" else 5
            if status == desired:
                return actual
            key = (session.source_app_user_model_id, actual)
            if key not in requested:
                requested.add(key)
                if action == "play":
                    await session.try_play_async()
                else:
                    await session.try_pause_async()
                # A successful request is not proof: read playback status again next poll.
        if attempt == 2 and url and action == "play":
            await asyncio.to_thread(_click_play, url)
        await asyncio.sleep(0.4)
    return None


def chrome_playback(title: str = "", action: str = "play", url: str = "") -> str | None:
    if sys.platform != "win32":
        return None
    try:
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
        async def run():
            manager = await Manager.request_async()
            return await _control_sessions(manager, title, action, url=url)
        return asyncio.run(asyncio.wait_for(run(), timeout=8))
    except Exception:
        return None


def register(reg):
    ctx = reg.context

    @reg.tool("Change the current Windows output volume or explicitly mute/unmute it, then read back the result.",
              params={"action": {"type": "string", "enum": ["up", "down", "set", "mute", "unmute"]},
                      "level": {"type": "integer", "description": "0-100 for set"}}, required=["action"], direct=True)
    def media_volume(action: str, level: int | None = None):
        from .soundcontrol import change_volume
        return change_volume(action, level)

    @reg.tool("Find a YouTube video, open it in the selected Chrome profile, request playback and check Windows playback state.",
              params={"query": {"type": "string"}}, direct=True)
    def play_youtube(query: str):
        from .chromeprofile import open_chrome_profile
        cfg = ctx.cfg.get("browser", {}) or {}
        if not cfg.get("chrome_profile"):
            return "Choose your Chrome profile before using personal-browser playback."
        query = query.strip()
        # Common speech spellings of this show's name should find full episodes rather than unrelated clips.
        if re.search(r"(?:tar+a?k|taarak).*mehta", query, re.I):
            query = "Taarak Mehta Ka Ooltah Chashmah full episode"
        url, title = video_url(query), ""
        if not url:
            web = getattr(ctx, "web", None)
            if web is None:
                return "YouTube search is unavailable right now."
            results = web.search(query + " site:youtube.com/watch", n=6)
            found = next(((r, video_url(r.url)) for r in results if video_url(r.url)), None)
            if not found:
                return "I couldn't find a direct video link. Please give me a more specific video title."
            result, url = found
            title = re.sub(r"\s*[-|]\s*YouTube\s*$", "", result.title, flags=re.I).strip()
        if not open_chrome_profile(cfg, url):
            return "I couldn't open the selected Chrome profile."
        ctx.youtube_target = {"url": url, "title": title}
        actual = chrome_playback(title, "play", url)
        if actual:
            return f"Playing {actual}."
        return "Opened the video in your Chrome profile, but I couldn't confirm playback. Say 'Annie, resume the video' to retry."

    @reg.tool("Play/resume or pause the requested Chrome video and verify its playback state.",
              params={"action": {"type": "string", "enum": ["play", "pause"]}}, direct=True)
    def youtube_playback(action: str = "play"):
        if action not in {"play", "pause"}:
            return "Choose play or pause."
        # Pause/resume the current video, including one opened manually after an earlier request.
        actual = chrome_playback("", action)
        if actual:
            return f"{'Playing' if action == 'play' else 'Paused'} {actual}."
        return "I couldn't confirm the video's playback state. Chrome may still be loading, or YouTube may need a first click on Play."
