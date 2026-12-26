import { assistantName } from "./name";
import { useCallback, useState } from "react";
import { api } from "./api";
import ControlDeck from "./components/ControlDeck";
import Conversation from "./components/Conversation";
import Drawer, { type Tab } from "./components/Drawer";
import Hero from "./components/Hero";
import { Activity, Approvals } from "./components/SidePanels";
import TopBar from "./components/TopBar";
import { relative } from "./format";
import { useAnnie } from "./useAnnie";

export default function App() {
  const annie = useAnnie();
  const [drawer, setDrawer] = useState<Tab | null>(null);
  const close = useCallback(() => setDrawer(null), []);
  const control = async (action: "listen" | "pause" | "resume") => {
    const result = await api.control(action);
    annie.setState((s) => ({ ...s, paused: result.paused }));
  };
  const next = annie.state.next_reminder;
  const hb = annie.state.heartbeat || {};

  return (
    <div className={`app mode-${annie.orbMode}`}>
      <div className="backdrop" aria-hidden />
      <TopBar state={annie.state} connected={annie.connected} stage={annie.stage} emotion={annie.emotion} />

      <main className="main">
        <div className="center">
          <Hero mode={annie.orbMode} emotion={annie.emotion} level={annie.level} lastWake={annie.lastWake} state={annie.state} messages={annie.messages} />
          <Conversation messages={annie.messages} connected={annie.connected} userName={annie.state.user} emotion={annie.emotion} />
        </div>
        <div className="right">
          <ControlDeck connected={annie.connected} voice={annie.state.mode === "voice"} paused={!!annie.state.paused} busy={/^(listening|transcribing|thinking|speaking)$/.test(annie.orbMode)} onControl={control} />
          <Approvals approvals={annie.approvals} />
          <Activity events={annie.activity} />
        </div>
      </main>

      <footer className="bottombar panel">
        <BarTile icon="◷" tint="butter" label="next reminder" onClick={() => setDrawer("reminders")}
          value={next ? `${next.text} · ${relative(next.due)}` : "none"} />
        <BarTile icon="✦" tint="lavender" label="memory" value="what I know ›" onClick={() => setDrawer("memory")} />
        <BarTile icon="✎" tint="peach" label="notes" rec={!!annie.recording} onClick={() => setDrawer("notes")}
          value={annie.recording ? `● recording ${annie.recording}` : "meetings & lectures ›"} />
        <BarTile icon="✉" tint="butter" label="mail" value="important ›" onClick={() => setDrawer("mail")} />
        <BarTile icon="✓" tint="mint" label="accuracy" value="test results ›" onClick={() => setDrawer("accuracy")} />
        <BarTile icon="⛉" tint="accent" label="privacy" value="your data ›" onClick={() => setDrawer("privacy")} />
        <BarTile icon="☏" tint="mint" label="phone" value="pair ›" onClick={() => setDrawer("phone")} />
        <div className="bar-spacer" />
        <div className="bar-btn static">
          <span className="label">listener</span>
          <span className={`bar-value ${hb.ok === false ? "warn" : ""}`}>
            {hb.expected ? (hb.ok === false ? "falling behind" : "healthy") : annie.state.mode === "text" ? "text mode" : "—"}
          </span>
        </div>
        <div className="bar-btn static">
          <span className="label">api</span>
          <span className="bar-value"><a href="/api/docs" target="_blank" rel="noreferrer">/api/docs</a></span>
        </div>
      </footer>

      {!annie.connected && (
        <div className="offline-banner">{assistantName()} is asleep. Start her with <code>start_annie.bat</code> (reconnecting by itself)…</div>
      )}
      <Drawer open={drawer} onClose={close} onTab={setDrawer} revision={annie.revision} />
    </div>
  );
}

function BarTile({ icon, tint, label, value, rec, onClick }: { icon: string; tint: string; label: string; value: string; rec?: boolean; onClick: () => void }) {
  return (
    <button className={`bar-btn ${rec ? "rec" : ""}`} onClick={onClick}>
      <span className={`bar-icon tint-${tint}`}>{icon}</span>
      <span className="bar-text">
        <span className="label">{label}</span>
        <span className="bar-value">{value}</span>
      </span>
    </button>
  );
}
