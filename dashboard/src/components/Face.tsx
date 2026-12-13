import { useEffect, useId, useRef, type MutableRefObject } from "react";
import type { OrbMode } from "../types";

/** Annie's own lightweight portrait; no borrowed face images are loaded. */
function AnniePortrait({ emotion = "happy" }: { emotion?: string }) {
  const id = useId().replace(/:/g, "");
  const closed = emotion === "sleepy" || emotion === "laugh";
  const worried = emotion === "sad" || emotion === "thinking";
  const surprised = emotion === "surprised";
  return (
    <svg viewBox="0 0 200 200" role="img" aria-label={`Annie, ${emotion}`}
      style={{ display: "block", width: "100%", height: "100%" }}>
      <defs>
        <linearGradient id={`${id}-bg`} x2="1" y2="1"><stop stopColor="#eaf6ff" /><stop offset="1" stopColor="#b9d8fc" /></linearGradient>
        <linearGradient id={`${id}-hair`} x2="0.8" y2="1"><stop stopColor="#9a603c" /><stop offset="1" stopColor="#4a281e" /></linearGradient>
        <clipPath id={`${id}-clip`}><circle cx="100" cy="100" r="99" /></clipPath>
      </defs>
      <g clipPath={`url(#${id}-clip)`}>
        <circle cx="100" cy="100" r="100" fill={`url(#${id}-bg)`} />
        <path d="M39 106Q28 21 100 19Q171 21 161 107L174 189H26Z" fill={`url(#${id}-hair)`} />
        <path d="M45 190Q49 163 84 161H116Q151 163 155 190V205H45Z" fill="#7daee9" />
        <path d="M87 146V165Q100 180 113 165V146" fill="#f1c6b5" />
        <path d="M59 172L86 161L100 178L114 161L141 173L124 191H76Z" fill="#edf5ff" />
        <path d="M49 93Q46 45 100 43Q154 45 151 93L146 126Q137 153 100 158Q63 153 54 126Z" fill="#ffe0cb" />
        <path d="M45 91Q40 31 103 27Q166 32 154 95Q137 88 130 64Q110 82 86 79L104 53Q83 83 45 91" fill={`url(#${id}-hair)`} />
        <path d="M58 62Q41 84 51 140L42 160Q28 100 47 59M144 62Q160 88 148 142L160 161Q173 100 153 59" fill="#71412c" />
        <path d="M40 91Q37 31 100 29Q163 31 160 91" fill="none" stroke="#edf5ff" strokeWidth="9" />
        <path d="M55 45L49 17L76 34M124 34L151 17L145 45" fill="#edf5ff" stroke="#83b8f1" strokeWidth="3" strokeLinejoin="round" />
        <path d="M55 32L56 22L68 33M132 33L144 22L145 32" fill="#9bcaff" />
        <rect x="31" y="84" width="20" height="42" rx="9" fill="#d9eaff" stroke="#76aeed" strokeWidth="4" />
        <rect x="149" y="84" width="20" height="42" rx="9" fill="#d9eaff" stroke="#76aeed" strokeWidth="4" />
        <path d={worried ? "M64 99L82 94M118 94L136 99" : "M63 96Q72 91 82 95M118 95Q128 91 137 96"}
          fill="none" stroke="#75472e" strokeWidth="3" strokeLinecap="round" />
        {closed ? <path d="M63 111Q73 118 83 110M117 110Q127 118 137 111" fill="none" stroke="#4d3029" strokeWidth="3" strokeLinecap="round" />
          : [73, 127].map((x) => <g key={x}>
            <ellipse cx={x} cy="111" rx="10" ry={surprised ? 14 : 12} fill="#fffaf4" />
            <ellipse cx={x} cy="113" rx="6.7" ry="10" fill="#986537" />
            <ellipse cx={x} cy="114" rx="3.7" ry="7" fill="#392b2a" />
            <circle cx={x - 2} cy="108" r="3" fill="white" />
            <circle cx={x + 2} cy="117" r="1.5" fill="#ffdf9e" />
            <path d={`M${x - 10} 107Q${x} 100 ${x + 10} 106`} fill="none" stroke="#4d3029" strokeWidth="2.8" strokeLinecap="round" />
          </g>)}
        <ellipse cx="63" cy="127" rx="11" ry={emotion === "shy" ? 6 : 4} fill="#ed9e9a" opacity="0.56" />
        <ellipse cx="137" cy="127" rx="11" ry={emotion === "shy" ? 6 : 4} fill="#ed9e9a" opacity="0.56" />
        <path d="M99 122L97 128H101" fill="none" stroke="#d9a28e" strokeWidth="1.4" strokeLinecap="round" />
        {surprised ? <ellipse cx="100" cy="140" rx="5" ry="7" fill="#a85b61" />
          : emotion === "laugh" ? <path d="M90 136Q100 142 110 136Q107 151 100 151Q93 151 90 136" fill="#ad6269" />
          : <path d={worried ? "M93 141Q100 137 107 141" : "M91 138Q100 147 109 138"} fill="none" stroke="#b76c72" strokeWidth="2.5" strokeLinecap="round" />}
        <path d="M157 48L159 41L161 48L168 50L161 52L159 59L157 52L150 50Z" fill="#fff" />
      </g>
    </svg>
  );
}

/** Her face in a soft circle: headers and chat bubbles. */
export function FaceAvatar({ emotion, size = 36 }: { emotion?: string; size?: number }) {
  return <span className="face-avatar" style={{ width: size, height: size }}><AnniePortrait emotion={emotion} /></span>;
}

type Props = { mode: OrbMode; emotion: string; level: MutableRefObject<number>; wakeAt: number };

/** The big live face: breathes, glows with the mic, a spinning arc while she thinks, pulses while she talks. */
export default function LiveFace({ mode, emotion, level, wakeAt }: Props) {
  const root = useRef<HTMLDivElement>(null);

  // mic level -> CSS variable, smoothed, without re-rendering
  useEffect(() => {
    let raf = 0;
    let shown = 0;
    const tick = () => {
      const target = mode === "listening" ? level.current : mode === "speaking" ? 0.35 + 0.25 * Math.sin(Date.now() / 140) : 0;
      shown += (target - shown) * 0.18;
      root.current?.style.setProperty("--lvl", shown.toFixed(3));
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [mode, level]);

  const face = mode === "offline" ? "sleepy" : mode === "thinking" || mode === "transcribing" ? "thinking" : emotion;

  // a little hop when the wake word is heard
  useEffect(() => {
    const el = root.current;
    if (!el || !wakeAt) return;
    el.classList.remove("lf-wake");
    void el.offsetWidth;
    el.classList.add("lf-wake");
    const t = window.setTimeout(() => el.classList.remove("lf-wake"), 1200);
    return () => window.clearTimeout(t);
  }, [wakeAt]);

  return (
    <div ref={root} className={`live-face lf-${mode}`}>
      <div className="lf-halo" />
      <div className="lf-ring" />
      <div className="lf-arc" />
      <div className="lf-disc">
        <AnniePortrait key={face} emotion={face} />
      </div>
      <span className="lf-spark s1">✦</span>
      <span className="lf-spark s2">✧</span>
      <span className="lf-spark s3">✦</span>
    </div>
  );
}
