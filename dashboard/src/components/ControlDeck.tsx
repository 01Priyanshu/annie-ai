import { useState } from "react";
import { api } from "../api";
import { isRemote } from "../remote";

type Props = { connected: boolean; voice: boolean; paused: boolean; busy: boolean; onControl: (action: "listen" | "pause" | "resume") => Promise<void> };
const SHORTCUTS = [
  ["Chrome", "Open Chrome", "↗"], ["WhatsApp", "Open WhatsApp", "↗"],
  ["Pause video", "Pause the video", "Ⅱ"], ["Resume video", "Resume the video", "▷"],
  ["Volume down", "Decrease the volume", "−"], ["Volume up", "Increase the volume", "+"],
];
export default function ControlDeck({ connected, voice, paused, busy, onControl }: Props) {
  const [pending, setPending] = useState("");
  const [error, setError] = useState("");
  const run = async (label: string, action: () => Promise<unknown>) => {
    if (pending) return;
    setPending(label); setError("");
    try { await action(); } catch (e) { setError(e instanceof Error ? e.message : "The command could not run."); }
    finally { setPending(""); }
  };
  const controlDisabled = !connected || !!pending;
  const disabled = controlDisabled || busy;
  return <section className="control-deck panel" aria-label="Annie controls">
    <div className="deck-heading"><div><span className="label">Your command desk</span><h2>One request. Then standby.</h2></div><span className={`standby-light ${paused ? "paused" : ""}`}>{paused ? "PAUSED" : connected ? "CONNECTED" : "OFFLINE"}</span></div>
    <div className="voice-actions">
      <button className="listen-button" disabled={disabled || !voice || isRemote()} onClick={() => run("Listening", () => onControl("listen"))}>◉ <span>Listen once</span></button>
      <button className="btn pause-button" disabled={controlDisabled || !voice || isRemote()} onClick={() => run(paused ? "Resuming" : "Pausing", () => onControl(paused ? "resume" : "pause"))}>{paused ? "Resume wake word" : "Pause wake word"}</button>
    </div>
    <p className="deck-hint">{!voice ? "Start Annie in voice mode to use the listening controls." : isRemote() ? "Use the microphone in chat to speak from this device." : paused ? "Wake detection is paused. A current request may finish. The microphone hardware stays on." : "Say “Annie” or “Hey Annie”, then speak when the status says listening."}</p>
    <div className="shortcut-grid">{SHORTCUTS.map(([label, command, icon]) => <button key={label} disabled={disabled} onClick={() => run(label, () => api.command(command))}><span>{icon}</span>{label}</button>)}</div>
    {pending && <p className="deck-feedback" role="status">{pending}… Check the action log for the result.</p>}
    {error && <p className="error-line" role="alert">{error}</p>}
  </section>;
}
