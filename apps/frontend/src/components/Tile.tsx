import type { CSSProperties } from "react";

export type TileState =
  | "correct"
  | "present"
  | "absent"
  | "input"
  | "cursor"
  | "empty"
  | "locked"
  | "reveal"
  | "spacer";

const STATE: Record<TileState, CSSProperties> = {
  correct: { background: "var(--correct)", color: "var(--correct-on)" },
  present: { background: "var(--present)", color: "var(--present-on)" },
  absent: { background: "var(--absent)", color: "var(--absent-on)" },
  input: { background: "var(--tile-input-bg)", color: "var(--text)", border: "2px solid var(--border-tile)" },
  cursor: { background: "transparent", color: "var(--text)", border: "2px solid var(--accent)" },
  empty: { background: "transparent", color: "transparent", border: "2px solid var(--empty-border)" },
  locked: { background: "var(--locked-bg)", color: "var(--locked-text)", border: "2px dashed var(--locked-border)" },
  reveal: { background: "var(--reveal-bg)", color: "var(--reveal-text)", border: "2px solid var(--reveal-border)" },
  spacer: { background: "var(--spacer-bg)", border: "2px dashed var(--spacer-border)" },
};

const MARK: Partial<Record<TileState, string>> = {
  correct: "✓",
  present: "●",
  absent: "✕",
};

// Screen-reader wording for judged tiles — mirrors STATE_NAME in Keyboard.tsx
// so the board and the on-screen keyboard announce grades identically.
const STATE_NAME: Partial<Record<TileState, string>> = {
  correct: "correct",
  present: "in answer, wrong spot",
  absent: "not in answer",
};

export interface TileProps {
  char?: string;
  state: TileState;
  /** tile edge length in px */
  size?: number;
  /** show the small state mark (✓ ● ✕) in the corner — used on the board */
  showMark?: boolean;
  animateIn?: boolean;
}

export function Tile({ char = "", state, size = 44, showMark = false, animateIn = false }: TileProps) {
  const width = state === "spacer" ? Math.round(size * 0.5) : size;
  const fontSize = Math.max(11, Math.round(size * (char.length > 1 ? 0.3 : 0.44)));
  const style: CSSProperties = {
    width,
    height: Math.round(size * 0.94),
    borderRadius: Math.round(size * 0.24),
    fontSize,
    ...STATE[state],
    animation: animateIn ? "tdle-pop 0.28s ease both" : undefined,
  };
  const mark = showMark ? MARK[state] : undefined;
  const label = STATE_NAME[state];
  // Judged tiles announce their letter + grade; decorative tiles (spacers,
  // pre-filled article/literal `locked` tiles, and empty/cursor slots) stay
  // out of the a11y tree so a screen reader isn't flooded with noise.
  const decorative = state === "spacer" || state === "locked" || !char;
  return (
    <div
      className="tile"
      style={style}
      aria-hidden={decorative || undefined}
      aria-label={label && char ? `${char}, ${label}` : undefined}
    >
      {char}
      {mark && (
        <span
          aria-hidden
          style={{
            position: "absolute",
            top: 4,
            right: 5,
            fontSize: Math.max(8, Math.round(size * 0.2)),
            lineHeight: 1,
            opacity: 0.85,
          }}
        >
          {mark}
        </span>
      )}
    </div>
  );
}
