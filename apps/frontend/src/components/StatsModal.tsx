import { Modal } from "./Modal";
import { ShareIcon } from "./icons";
import { LoadingState, ErrorState } from "./states";
import type { StatsView } from "../api/types";

const GUESS_LABELS = ["1", "2", "3", "4", "5", "X"];

export interface StatsModalProps {
  stats: StatsView | null;
  loading?: boolean;
  error?: string | null;
  onRetry?: () => void;
  countdown: string;
  /** guesses used for today's completed game (1..5), to highlight its bar */
  highlightGuess?: number | null;
  onClose: () => void;
  onShare?: () => void;
}

/** Rebuild the 6-bar distribution ([g1..g5, losses]) from the server's win-only
 *  guess_distribution plus played/wins. */
function toBars(stats: StatsView): number[] {
  const wins = [1, 2, 3, 4, 5].map((k) => stats.guess_distribution[String(k)] ?? 0);
  const losses = Math.max(0, stats.played - stats.wins);
  return [...wins, losses];
}

export function StatsModal({ stats, loading, error, onRetry, countdown, highlightGuess, onClose, onShare }: StatsModalProps) {
  const bars = stats ? toBars(stats) : [];
  const maxV = Math.max(1, ...bars);
  const highlightIndex = highlightGuess && highlightGuess >= 1 && highlightGuess <= 5 ? highlightGuess - 1 : -1;

  return (
    <Modal onClose={onClose} labelledBy="stats-title" maxWidth={520}>
      <div className="spread">
        <span id="stats-title" style={{ fontSize: 22, fontWeight: 800 }}>Statistics</span>
      </div>

      {loading && !stats ? (
        <LoadingState label="Loading your stats…" />
      ) : error && !stats ? (
        <ErrorState message={error} onRetry={onRetry} />
      ) : stats ? (
        <>
          <div className="stat-grid">
            <div className="stat"><span className="num">{stats.played}</span><span className="lbl">Played</span></div>
            <div className="stat"><span className="num">{Math.round(stats.win_pct)}</span><span className="lbl">Win %</span></div>
            <div className="stat"><span className="num" style={{ color: "var(--accent)" }}>{stats.current_streak}</span><span className="lbl">Current streak</span></div>
            <div className="stat"><span className="num">{stats.max_streak}</span><span className="lbl">Max streak</span></div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
            <span className="eyebrow">Guess distribution</span>
            {stats.played === 0 ? (
              <span style={{ fontSize: 13, color: "var(--muted-2)" }}>Play your first daily to start building your history.</span>
            ) : (
              bars.map((v, i) => {
                const hot = i === highlightIndex;
                const w = Math.max(8, Math.round((v / maxV) * 100));
                return (
                  <div key={i} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="mono" style={{ fontSize: 13, fontWeight: 700, width: 12, color: "var(--muted)" }}>
                      {GUESS_LABELS[i]}
                    </span>
                    <div style={{ flex: 1, height: 24, background: "var(--surface-2)", borderRadius: 6, overflow: "hidden" }}>
                      <div
                        style={{
                          height: "100%",
                          width: `${w}%`,
                          minWidth: 26,
                          borderRadius: 6,
                          background: hot ? "var(--accent)" : "var(--border-strong)",
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "flex-end",
                          paddingRight: 8,
                          color: hot ? "var(--accent-on)" : "var(--muted)",
                          fontSize: 12,
                          fontWeight: 700,
                          fontFamily: "var(--mono)",
                        }}
                      >
                        {v}
                      </div>
                    </div>
                  </div>
                );
              })
            )}
            {highlightIndex >= 0 && (
              <span style={{ fontSize: 11, color: "var(--muted-2)" }}>
                Highlighted bar = today's result ({highlightGuess} guesses).
              </span>
            )}
          </div>
        </>
      ) : null}

      <div
        style={{
          borderTop: "1px solid var(--border)",
          paddingTop: 16,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
          <span style={{ fontSize: 11, color: "var(--muted-2)" }}>NEXT TRIVIADLE</span>
          <span className="mono" style={{ fontSize: 24, fontWeight: 700, letterSpacing: "0.02em" }}>{countdown}</span>
          <span style={{ fontSize: 10, color: "var(--faint)" }}>Resets 00:00 UTC</span>
        </div>
        {onShare && (
          <button type="button" className="btn btn-primary" style={{ height: 48, padding: "0 20px" }} onClick={onShare}>
            <ShareIcon size={16} /> Share
          </button>
        )}
      </div>
    </Modal>
  );
}
