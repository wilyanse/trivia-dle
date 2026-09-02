import type { WordCell } from "../game/logic";

const CELL: Record<WordCell, { bg: string; fg: string; mark: string }> = {
  g: { bg: "var(--correct)", fg: "var(--correct-on)", mark: "✓" },
  y: { bg: "var(--present)", fg: "var(--present-on)", mark: "●" },
  x: { bg: "var(--absent)", fg: "var(--absent-on)", mark: "✕" },
};

export function ShareGrid({ rows, size = 40 }: { rows: WordCell[][]; size?: number }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: Math.round(size * 0.16), alignItems: "center" }}>
      {rows.map((row, ri) => (
        <div key={ri} style={{ display: "flex", gap: Math.round(size * 0.16) }}>
          {row.map((c, ci) => {
            const s = CELL[c];
            return (
              <div
                key={ci}
                style={{
                  width: size,
                  height: size,
                  borderRadius: Math.round(size * 0.26),
                  background: s.bg,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  flex: "0 0 auto",
                  color: s.fg,
                  fontSize: Math.round(size * 0.42),
                  lineHeight: 1,
                }}
              >
                {s.mark}
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}
