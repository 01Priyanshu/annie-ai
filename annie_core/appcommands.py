"""Route clear app-opening commands to the requested device before asking the model."""
import re

COMMON_APPS = {
    "whatsapp", "spotify", "word", "microsoft word", "excel", "microsoft excel",
    "powerpoint", "microsoft powerpoint", "notepad", "calculator", "chrome", "edge",
    "firefox", "vs code", "vscode", "visual studio code", "file explorer", "explorer",
    "settings", "paint", "terminal", "powershell", "command prompt", "task manager",
    "discord", "teams", "microsoft teams", "outlook", "microsoft outlook", "slack",
    "zoom", "telegram", "instagram", "camera", "messages",
}


def app_open_route(text, aliases=(), assistant_name="Annie", origin="voice"):
    value = text.strip()
    value = re.sub(r"^(?:hey|hi|okay|ok|yo)\b[,\s]*", "", value, flags=re.I)
    value = re.sub(r"^" + re.escape(assistant_name) + r"\b[,\s]*", "", value, flags=re.I)
    match = re.fullmatch(r"(?:(?:please|can you|could you|would you|will you)\s+)*"
                         r"(?:open|launch|start)\s+(.+?)\s*[.!?]*", value, flags=re.I)
    if not match:
        return None
    target = match.group(1).strip().rstrip(".!?")
    if origin == "voice":
        # Whisper can hear "WhatsApp" as "what sir". Keep this correction
        # within an explicit app-open command and leave device parsing intact.
        target = re.sub(r"^(?:(?:the|my)\s+)?what\s+sir\b", "WhatsApp", target, flags=re.I)
    for _ in range(3):
        target = re.sub(r"(?:,\s*|\s+)(?:please|for me|sir|thanks|thank you)$", "", target, flags=re.I)
    device = re.search(r"\s+(?:on|in)\s+(?:(?:my|the|this)\s+)?(phone|laptop|computer|pc|desktop)$", target, re.I)
    destination = "phone" if origin == "phone" else "laptop"
    if device:
        destination = "phone" if device.group(1).lower() == "phone" else "laptop"
        target = target[:device.start()].strip()
    target = re.sub(r"^(?:the|my)\s+", "", target, flags=re.I)
    target = " ".join(target.lower().split())
    target = re.sub(r"^what'?s\s+app\b", "whatsapp", target)
    target = re.sub(r"\s+(?:app|application|program)$", "", target, flags=re.I)
    known = COMMON_APPS | {str(name).lower().strip() for name in aliases}
    if target not in known:
        return None  # Complex actions, URLs, files and unknown names keep their existing routes.
    tool = "phone_open_app" if destination == "phone" else "open_app"
    return tool, {"name": target}
