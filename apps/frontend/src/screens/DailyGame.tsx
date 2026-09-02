import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { GameBoard } from "../components/GameBoard";
import { ResultModal } from "../components/ResultModal";
import { LoadingState, ErrorState } from "../components/states";
import { ShareIcon, ChevronRight } from "../components/icons";
import { useCountdown } from "../hooks";
import { useAuth } from "../auth";
import * as api from "../api/client";
import { ApiError } from "../api/client";
import type { DailyState, WordCell } from "../api/types";
import { cacheDaily, readLastCachedDaily, isTerminal, shareRowsFor, scoreLabel, winningGuessNumber } from "../game/daily";
import { buildShareText } from "../game/logic";

export interface TodaySummary {
  won: boolean;
  winningGuess: number | null;
  puzzleNumber: number;
  shareRows: WordCell[][];
  scoreLabel: string; // "n/5" or "X/5" — precomputed so share text can't recompute it wrong
}

export interface DailyGameProps {
  onComplete: (summary: TodaySummary) => void;
}

export function DailyGame({ onComplete }: DailyGameProps) {
  const navigate = useNavigate();
  const countdown = useCountdown();
  const { ensureIdentity } = useAuth();

  // Server state is the source of truth; a cached copy paints instantly on reload.
  const [state, setState] = useState<DailyState | null>(() => readLastCachedDaily());
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [guessError, setGuessError] = useState<string | null>(null);
  const [showResult, setShowResult] = useState(false);
  const reported = useRef(false);

  const apply = useCallback((next: DailyState) => {
    setState(next);
    cacheDaily(next);
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      apply(await api.getDaily());
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : "Failed to load today's puzzle.");
    } finally {
      setLoading(false);
    }
  }, [apply]);

  useEffect(() => {
    load();
  }, [load]);

  // Report completion once (covers both finishing live and resuming a finished game).
  useEffect(() => {
    if (!state || !isTerminal(state) || reported.current) return;
    reported.current = true;
    onComplete({
      won: state.status === "won",
      winningGuess: winningGuessNumber(state),
      puzzleNumber: state.puzzle_id,
      shareRows: shareRowsFor(state),
      scoreLabel: scoreLabel(state),
    });
  }, [state, onComplete]);

  const submit = useCallback(
    async (guess: string) => {
      setSubmitting(true);
      setGuessError(null);
      try {
        await ensureIdentity(); // guest is fine; needed before a guess
        const next = await api.postGuess(guess);
        apply(next);
        if (isTerminal(next)) setShowResult(true);
      } catch (e) {
        setGuessError(e instanceof ApiError ? e.message : "Couldn't submit your guess. Try again.");
      } finally {
        setSubmitting(false);
      }
    },
    [apply, ensureIdentity],
  );

  const shareRows = useMemo(() => (state ? shareRowsFor(state) : []), [state]);

  const copyShare = async () => {
    if (!state || !isTerminal(state)) return;
    const text = buildShareText(state.puzzle_id, shareRows, scoreLabel(state));
    try { await navigator.clipboard.writeText(text); } catch { /* ignore */ }
  };

  // --- states: initial load / hard error -----------------------------------
  if (!state && loading) {
    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 620 }}>
        <LoadingState label="Loading today's puzzle…" />
      </div>
    );
  }
  if (!state) {
    return (
      <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 620 }}>
        <ErrorState message={loadError ?? "Couldn't load today's puzzle."} onRetry={load} />
      </div>
    );
  }

  const result: "win" | "lose" | null = state.status === "won" ? "win" : state.status === "lost" ? "lose" : null;

  return (
    <div className="container" style={{ padding: "28px 20px 48px", maxWidth: 620 }}>
      <GameBoard
        state={state}
        submitting={submitting}
        guessError={guessError}
        onSubmit={submit}
        questionLabel="TODAY'S QUESTION"
      />

      {/* completed footer (after closing the modal, or when resuming a finished game) */}
      {result && !showResult && (
        <div className="card" style={{ padding: 18, display: "flex", flexDirection: "column", gap: 14, marginTop: 18 }}>
          <div className="spread">
            <div className="stack" style={{ gap: 2 }}>
              <span style={{ fontSize: 15, fontWeight: 700 }}>
                {result === "win" ? "Solved today's Triviadle" : "Out of guesses"}
              </span>
              <span style={{ fontSize: 13, color: "var(--muted)" }}>Next puzzle in {countdown}</span>
            </div>
            <button type="button" className="btn btn-primary" style={{ height: 46, padding: "0 18px" }} onClick={copyShare}>
              <ShareIcon size={16} /> Share
            </button>
          </div>
          <button type="button" className="btn btn-secondary btn-block" onClick={() => navigate("/practice")}>
            Play practice mode <ChevronRight size={18} />
          </button>
        </div>
      )}

      {result && showResult && (
        <ResultModal
          state={state}
          scoreLabel={scoreLabel(state)}
          shareRows={shareRows}
          countdown={countdown}
          onClose={() => setShowResult(false)}
          onPractice={() => { setShowResult(false); navigate("/practice"); }}
        />
      )}
    </div>
  );
}
