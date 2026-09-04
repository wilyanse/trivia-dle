/* Shared, presentational game board for the daily and practice screens — the same
   mechanic in both (free-form guess 1, then a length-locked letter grid for 2–5 with
   pre-filled article/space/literal tiles). It owns only the in-flight input; the parent
   owns loading, persistence, submission, and the terminal UI. Grading is server-side. */

import { useCallback, useEffect, useMemo, useState } from "react";
import { GuessRow, activeCells, activeCellsHardMode, type Cell } from "./GuessGrid";
import { Keyboard } from "./Keyboard";
import { LockIcon } from "./icons";
import { coreLetters, keyboardFromGuesses } from "../game/logic";
import { getHardMode, computeConstraints, mergeWithLocked, validateHardMode } from "../game/hardMode";
import type { GameStatus, GuessView } from "../api/types";

/** Fields common to DailyState and PracticeState that the board needs to render. */
export interface BoardState {
  question: string;
  category: string | null;
  status: GameStatus;
  guess_number: number;
  lens: number[] | null;
  article: string | null;
  word_templates: string[] | null;
  clues: string[];
  guesses: GuessView[];
}

interface GameBoardProps {
  state: BoardState;
  submitting: boolean;
  guessError: string | null;
  onSubmit: (guess: string) => void;
  questionLabel?: string;
}

export function GameBoard({ state, submitting, guessError, onSubmit, questionLabel = "THE QUESTION" }: GameBoardProps) {
  const [typed, setTyped] = useState("");
  const [typedGuess1, setTypedGuess1] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);
  const [hardMode] = useState(getHardMode);

  const structureReady = state.lens != null;
  const total = useMemo(() => (state.lens ? state.lens.reduce((a, b) => a + b, 0) : 0), [state.lens]);
  const inProgress = state.status === "in_progress";
  const phase: "guess1" | "grid" = structureReady ? "grid" : "guess1";
  const kb = useMemo(() => keyboardFromGuesses(state.guesses), [state.guesses]);
  const guessNo = state.guess_number;

  const constraints = useMemo(
    () => (hardMode && phase === "grid" ? computeConstraints(state.guesses) : null),
    [hardMode, phase, state.guesses],
  );
  const lockedCount = constraints ? constraints.locked.filter(Boolean).length : 0;
  const maxUserInput = total - lockedCount;

  // Clear the in-flight input whenever the server records a new guess (or resets round).
  const guessCount = state.guesses.length;
  useEffect(() => {
    setTyped("");
    setTypedGuess1("");
    setLocalError(null);
  }, [guessCount]);

  const submitGuess1 = useCallback(() => {
    const t = typedGuess1.trim();
    if (!inProgress || submitting || !t) return;
    onSubmit(t);
  }, [inProgress, submitting, typedGuess1, onSubmit]);

  const submitGrid = useCallback(() => {
    if (!inProgress || submitting) return;
    if (constraints) {
      if (typed.length !== maxUserInput) return;
      const full = mergeWithLocked(typed, constraints.locked);
      const err = validateHardMode(full, constraints);
      if (err) { setLocalError(err); return; }
      onSubmit(full);
    } else {
      if (typed.length !== total || total === 0) return;
      onSubmit(typed);
    }
  }, [inProgress, submitting, typed, total, constraints, maxUserInput, onSubmit]);

  const onKey = useCallback(
    (key: string) => {
      if (!inProgress || submitting) return;
      setLocalError(null);
      const max = constraints ? maxUserInput : total;
      if (key === "BACK") setTyped((t) => t.slice(0, -1));
      else if (key === "ENTER") submitGrid();
      else if (/^[A-Z]$/.test(key)) setTyped((t) => (t.length < max ? t + key : t));
    },
    [inProgress, submitting, submitGrid, total, constraints, maxUserInput],
  );

  // Physical keyboard while in the grid phase.
  useEffect(() => {
    if (phase !== "grid" || !inProgress || submitting) return;
    const handler = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === "Backspace") { e.preventDefault(); onKey("BACK"); }
      else if (e.key === "Enter") { e.preventDefault(); onKey("ENTER"); }
      else if (/^[a-zA-Z]$/.test(e.key)) onKey(e.key.toUpperCase());
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [phase, inProgress, submitting, onKey]);

  return (
    <div className="stack" style={{ gap: 18 }}>
      {/* progress */}
      <div className="spread">
        <span className="eyebrow">Guess {Math.min(guessNo, 5)} of 5</span>
        <div className="dots">
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} data-on={i < guessNo} />
          ))}
        </div>
      </div>

      {/* question */}
      <div className="card" style={{ padding: "22px 24px", display: "flex", flexDirection: "column", gap: 10 }}>
        <div className="spread">
          <span className="mono" style={{ fontSize: 11, letterSpacing: "0.12em", color: "var(--accent)" }}>{questionLabel}</span>
          {state.category && (
            <span className="mono" style={{ fontSize: 11, letterSpacing: "0.08em", color: "var(--muted-2)" }}>
              {state.category.toUpperCase()}
            </span>
          )}
        </div>
        <div style={{ fontSize: 22, fontWeight: 700, lineHeight: 1.3 }}>{state.question}</div>
      </div>

      {/* history */}
      {state.guesses.length > 0 && (
        <div className="card-2" style={{ padding: "14px 16px", display: "flex", flexDirection: "column", gap: 10 }}>
          <span className="eyebrow">Your guesses</span>
          {state.guesses.map((g, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className="mono" style={{ fontSize: 11, color: "var(--muted-2)", width: 12 }}>{g.guess_number}</span>
              {g.letter_states ? (
                <GuessRow
                  cells={coreLetters(g.text).split("").map((ch, idx) => ({ char: ch, state: g.letter_states![idx] }) as Cell)}
                  lens={state.lens ?? []}
                  article={state.article}
                  templates={state.word_templates}
                  size={26}
                  showMark
                />
              ) : (
                <span style={{ fontSize: 14, color: "var(--muted)", fontStyle: "italic" }}>“{g.text}”</span>
              )}
            </div>
          ))}
        </div>
      )}

      {/* current turn — guess 1 free-form */}
      {inProgress && phase === "guess1" && (
        <div className="stack" style={{ gap: 12 }}>
          <div className="stack" style={{ gap: 10 }}>
            <span className="eyebrow">Your answer</span>
            <input
              className="input"
              autoFocus
              placeholder="Type your answer…"
              value={typedGuess1}
              onChange={(e) => setTypedGuess1(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && submitGuess1()}
              disabled={submitting}
              style={{ fontSize: 18, height: 56 }}
            />
            <span style={{ fontSize: 13, color: "var(--muted-2)" }}>Any length. Colors and structure unlock on your next guess.</span>
          </div>
          <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
            <button type="button" className="btn btn-primary" style={{ flex: 1, minWidth: 200 }} onClick={submitGuess1} disabled={submitting || !typedGuess1.trim()}>
              {submitting ? "Checking…" : "Submit guess"}
            </button>
            <span
              className="row"
              style={{ gap: 8, padding: "0 14px", height: 44, background: "var(--surface-2)", borderRadius: 12, fontSize: 13, color: "var(--muted-2)" }}
            >
              <LockIcon size={15} /> Clues from guess 3
            </span>
          </div>
        </div>
      )}

      {/* current turn — length-locked grid */}
      {inProgress && phase === "grid" && (
        <div className="stack" style={{ gap: 10 }}>
          <span className="mono" style={{ fontSize: 11, letterSpacing: "0.1em", color: "var(--accent)" }}>
            Guess {guessNo} · your turn{hardMode ? " · hard" : ""}
          </span>
          <GuessRow
            cells={constraints ? activeCellsHardMode(typed, total, constraints.locked) : activeCells(typed, total)}
            lens={state.lens ?? []}
            article={state.article}
            templates={state.word_templates}
            size={40}
          />
        </div>
      )}

      {/* per-guess error (hard-mode validation, length, rate-limit, network) */}
      {(localError || guessError) && (
        <div role="alert" style={{ fontSize: 13, color: "var(--danger)", background: "var(--danger-bg)", padding: "10px 14px", borderRadius: 12 }}>
          {localError || guessError}
        </div>
      )}

      {/* clue panel */}
      {guessNo >= 3 && (
        <div className="card" style={{ padding: "16px 18px", display: "flex", flexDirection: "column", gap: 12 }}>
          <div className="spread">
            <span className="mono" style={{ fontSize: 11, letterSpacing: "0.12em", color: "var(--accent)" }}>
              CLUES · {state.clues.length} OF 3
            </span>
          </div>
          {[0, 1, 2].map((i) => {
            const unlocked = i < state.clues.length;
            return (
              <div key={i} style={{ display: "flex", gap: 10, alignItems: "flex-start", opacity: unlocked ? 1 : 0.4 }}>
                <div
                  style={{
                    width: 24, height: 24, borderRadius: 8, flex: "0 0 auto",
                    background: unlocked ? "var(--accent-soft)" : "var(--surface-2)",
                    color: unlocked ? "var(--accent)" : "var(--muted-2)",
                    display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13, fontWeight: 700,
                  }}
                >
                  {i + 1}
                </div>
                <span style={{ fontSize: 14, color: unlocked ? "var(--text-2)" : "var(--muted-2)", lineHeight: 1.45 }}>
                  {unlocked ? state.clues[i] : `Unlocks at guess ${i + 3}`}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {/* keyboard */}
      {inProgress && phase === "grid" && (
        <div style={{ marginTop: 4 }}>
          <Keyboard keyStates={kb} onKey={onKey} keyHeight={50} disabled={submitting} />
        </div>
      )}
    </div>
  );
}
