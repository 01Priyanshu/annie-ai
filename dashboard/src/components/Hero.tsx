import { useState, type MutableRefObject } from "react";
import type { AnnieState, Message, OrbMode } from "../types";
import AvatarViewport from "./AvatarViewport";
import LiveFace from "./Face";

const LABELS: Record<OrbMode, [string, string]> = {
  idle: ["Ready when you are", "Say Annie or Hey Annie, or type below"],
  listening: ["I'm listening", "Go ahead, take your time"],
  transcribing: ["Catching that", "Turning your words into text"],
  thinking: ["Hmm, let me think", "Working out what to do"],
  speaking: ["Talking", "Answering out loud"],
  alert: ["I need your OK", "Say yes or no, or tap a button on the right"],
  offline: ["Asleep", "Start me up to connect"],
};

type Props = {
  mode: OrbMode;
  emotion: string;
  level: MutableRefObject<number>;
  lastWake: number;
  state: AnnieState;
  messages: Message[];
};

export default function Hero({ mode, emotion, level, lastWake, state, messages }: Props) {
  const [look, setLook] = useState<"character" | "portrait">(() => {
    try { return localStorage.getItem("annie-appearance") === "portrait" ? "portrait" : "character"; } catch { return "character"; }
  });
  const choose = (value: "character" | "portrait") => {
    setLook(value);
    try { localStorage.setItem("annie-appearance", value); } catch { /* appearance is still usable without storage */ }
  };
  const [title, sub] = mode !== "offline" && state.paused ? ["Listening paused", "Resume wake detection when you’re ready"] : LABELS[mode];
  const lastYou = [...messages].reverse().find((m) => m.role === "you");
  const hb = state.heartbeat || {};
  const phrase = state.wake_phrase && !state.wake_phrase.startsWith("(") ? state.wake_phrase : null;

  return (
    <section className={`hero panel mode-${mode}`}>
      <div className="face-wrap">
        <div className="appearance-switch" aria-label="Character appearance"><button aria-pressed={look === "character"} onClick={() => choose("character")}>3D character</button><button aria-pressed={look === "portrait"} onClick={() => choose("portrait")}>Portrait</button></div>
        {look === "character" ? <AvatarViewport /> : <LiveFace mode={mode} emotion={emotion} level={level} wakeAt={lastWake} />}
        <span className="character-caption">ANNIE / PERSONAL ASSISTANT</span>
      </div>
      <div className="hero-info">
        <div className="label">Live status</div>
        <h1 className="hero-title">{title}</h1>
        <p className="hero-sub">{sub}</p>

        <div className="hero-heard">
          <div className="label">you said</div>
          <div className="heard-text">{lastYou ? `“${lastYou.text}”` : "Nothing yet today"}</div>
        </div>

        <div className="hero-stats">
          <Stat k="wake word" v={phrase ? `“${phrase}”` : state.mode === "text" ? "text mode" : "—"} tint="peach" />
          <Stat k="hearing" v={state.stt || "—"} tint="mint" />
          <Stat k="mic" v={hb.expected ? `${Math.round((100 * hb.frames) / hb.expected)}% · ${hb.level_dbfs} dB` : "—"} tint="butter" />
          <Stat k="reply model" v={state.fast_model || "—"} tint="lavender" />
        </div>
      </div>
    </section>
  );
}

function Stat({ k, v, tint }: { k: string; v: string; tint: string }) {
  return (
    <div className={`stat tint-${tint}`}>
      <div className="label">{k}</div>
      <div className="stat-v">{v}</div>
    </div>
  );
}
