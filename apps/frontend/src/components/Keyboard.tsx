import type { CSSProperties } from "react";
import type { LetterState } from "../game/logic";

const ROWS = [
  "QWERTYUIOP".split(""),
  "ASDFGHJKL".split(""),
  ["ENTER", ..."ZXCVBNM".split(""), "BACK"],
];

const STATE_NAME: Record<LetterState, string> = {
  correct: "correct",
  present: "in answer, wrong spot",
  absent: "not in answer",
};

export interface KeyboardProps {
  keyStates?: Record<string, LetterState>;
  onKey: (key: string) => void; // A-Z, "ENTER", "BACK"
  keyHeight?: number;
  disabled?: boolean;
}

export function Keyboard({ keyStates = {}, onKey, keyHeight = 52, disabled = false }: KeyboardProps) {
  const keyStyle = (k: string): CSSProperties => {
    const st = keyStates[k];
    const wide = k === "ENTER" || k === "BACK";
    let background = "var(--key-bg)";
    let color = "var(--key-text)";
    let stripe = "transparent";
    let stripeStyle = "solid";
    if (st === "correct") { background = "var(--correct)"; color = "var(--correct-on)"; stripe = "rgba(0,0,0,.35)"; stripeStyle = "solid"; }
    else if (st === "present") { background = "var(--present)"; color = "var(--present-on)"; stripe = "rgba(0,0,0,.35)"; stripeStyle = "dashed"; }
    else if (st === "absent") { background = "var(--absent)"; color = "var(--absent-on)"; }
    return {
      flex: wide ? 1.7 : 1,
      minWidth: 0,
      height: keyHeight,
      padding: 0,
      border: "none",
      borderRadius: 10,
      background,
      color,
      fontFamily: "var(--font)",
      fontWeight: 600,
      fontSize: wide ? 11 : 17,
      letterSpacing: wide ? "0.06em" : 0,
      cursor: disabled ? "default" : "pointer",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      borderBottom: `3px ${stripeStyle} ${stripe}`,
      boxShadow: `0 2px 0 var(--key-shadow)`,
      opacity: disabled ? 0.55 : 1,
    };
  };

  return (
    <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 6 }}>
      {ROWS.map((row, ri) => (
        <div key={ri} style={{ display: "flex", gap: 6, justifyContent: "center", width: "100%" }}>
          {row.map((k) => {
            const st = keyStates[k];
            return (
              <button
                key={k}
                type="button"
                style={keyStyle(k)}
                disabled={disabled}
                aria-label={st ? `${k}, ${STATE_NAME[st]}` : k === "BACK" ? "backspace" : k}
                onClick={() => onKey(k)}
              >
                {k === "BACK" ? "⌫" : k}
              </button>
            );
          })}
        </div>
      ))}
    </div>
  );
}
