import { useEffect, useRef, useState } from "react";

/** Reuses the desktop character renderer without starting another microphone. */
export default function AvatarViewport() {
  const frame = useRef<HTMLIFrameElement>(null);
  const [attempt, setAttempt] = useState(0);
  const [status, setStatus] = useState<"checking" | "loading" | "ready" | "error">("checking");
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    const abort = new AbortController();
    setStatus("checking");
    const fail = (message: string) => { if (active) { setError(message); setStatus("error"); } };
    const onMessage = (event: MessageEvent) => {
      if (event.origin !== location.origin || event.source !== frame.current?.contentWindow) return;
      if (event.data?.type === "annie-avatar-ready") { clearTimeout(timeout); setStatus("ready"); }
      if (event.data?.type === "annie-avatar-error") fail("The character could not load. Rebuild her model, then retry.");
    };
    window.addEventListener("message", onMessage);
    const timeout = window.setTimeout(() => { abort.abort(); fail("The character is taking too long to load. Check the model and graphics support, then retry."); }, 25000);
    void fetch("/avatar/annie.vrm", { method: "HEAD", signal: abort.signal }).then((res) => {
      if (!res.ok || /text\/html/i.test(res.headers.get("content-type") || "")) {
        fail("Annie’s character model is missing. Build it once using the command below.");
      } else if (active) setStatus("loading");
    }).catch(() => { if (!abort.signal.aborted) fail("Could not check Annie’s character model. Check the local connection, then retry."); });
    return () => { active = false; abort.abort(); clearTimeout(timeout); window.removeEventListener("message", onMessage); };
  }, [attempt]);

  const ws = `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/ws`;
  const query = new URLSearchParams({ embedded: "1", standalone: "1", frame: "upper", fps: "30", asleep_fps: "10", busy_fps: "15", scale: "1", tex: "1024", season: "0", ws });
  return (
    <div className="character-view">
      {(status === "loading" || status === "ready") && <iframe ref={frame} key={attempt} title="Annie’s live 3D character" src={`/avatar.html?${query}`} />}
      {status !== "ready" && <div className="character-notice" role="status">
        <span className="label">3D character</span>
        <p>{status === "error" ? error : "Loading Annie’s character…"}</p>
        {status === "error" && <><code>.\.venv\Scripts\python -m annie.avatar --build</code><small>Then run npm.cmd --prefix .\dashboard run build and restart Annie.</small><button className="btn" onClick={() => setAttempt((n) => n + 1)}>Retry character</button></>}
      </div>}
    </div>
  );
}
