import { useState } from "react";
import { Modal } from "./Modal";
import { ShareGrid } from "./ShareGrid";
import { GuessRow, type Cell } from "./GuessGrid";
import { CheckIcon, EyeIcon, ShareIcon, CopyIcon } from "./icons";
import { buildShareText, coreLetters, type WordCell } from "../game/logic";
import { winningGuessNumber } from "../game/daily";
import type { DailyState } from "../api/types";

export interface ResultModalProps {
  state: DailyState; // terminal (won/lost)
  scoreLabel: string; // "n/5" or "X/5"
  shareRows: WordCell[][];
  countdown: string;
  onClose: () => void;
  onPractice: () => void;
}

export function ResultModal({ state, scoreLabel, shareRows, countdown, onClose, onPractice }: ResultModalProps) {
  const [copied, setCopied] = useState(false);
  const win = state.status === "won";
  const answer = state.answer ?? "";
  const guessesUsed = winningGuessNumber(state);
  const cluesUsed = state.clues.length;

  const copy = async () => {
    const text = buildShareText(state.puzzle_id, shareRows, win ? "win" : "lose");
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  const share = async () => {
    const text = buildShareText(state.puzzle_id, shareRows, win ? "win" : "lose");
    if (navigator.share) {
      try {
        await navigator.share({ text });
        return;
      } catch {
        /* fall through to copy */
      }
    }
    copy();
  };

  // Reveal grid on loss: judged letters of the answer (article stripped, as the
  // server derives it), placed onto the '_' slots of the revealed templates.
  const displayWords = answer.trim().split(/\s+/).filter(Boolean);
  if (state.article && displayWords.length) displayWords.shift();
  const judged = coreLetters(displayWords.join(""));
  const revealCells: Cell[] = judged.split("").map((ch) => ({ char: ch, state: "reveal" }));
  const scoreDisplay = `${scoreLabel}${cluesUsed ? ` · ${cluesUsed} CLUE${cluesUsed > 1 ? "S" : ""}` : ""}`;

  return (
    <Modal onClose={onClose} labelledBy="result-title">
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
        <div
          style={{
            width: 56,
            height: 56,
            borderRadius: "50%",
            background: win ? "var(--correct)" : "var(--accent-soft)",
            color: win ? "#fff" : "var(--accent)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          {win ? <CheckIcon size={30} /> : <EyeIcon size={30} />}
        </div>
        <div id="result-title" style={{ fontSize: 26, fontWeight: 800, letterSpacing: "-0.01em" }}>
          {win ? "Brilliant!" : "So close!"}
        </div>
        {win ? (
          <div style={{ fontSize: 15, color: "var(--muted)" }}>
            Solved today's Triviadle in <b style={{ color: "var(--text)" }}>{guessesUsed} of 5</b>
          </div>
        ) : (
          <div style={{ fontSize: 15, color: "var(--muted)" }}>No luck today. The answer was:</div>
        )}
      </div>

      {win ? (
        <div style={{ display: "flex", justifyContent: "center" }}>
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 8,
              background: "var(--success-bg)",
              color: "var(--success)",
              fontWeight: 700,
              fontSize: 15,
              padding: "8px 16px",
              borderRadius: 12,
            }}
          >
            <CheckIcon size={15} /> {answer}
          </span>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 12, alignItems: "center" }}>
          <GuessRow cells={revealCells} lens={state.lens ?? []} article={state.article} templates={state.word_templates} size={38} />
          <div style={{ fontSize: 18, fontWeight: 700, color: "var(--reveal-text)" }}>{answer}</div>
        </div>
      )}

      <div className="card-2" style={{ padding: 18, display: "flex", flexDirection: "column", gap: 12, alignItems: "center" }}>
        <div className="spread" style={{ width: "100%" }}>
          <span className="mono" style={{ fontSize: 11, color: "var(--muted-2)", letterSpacing: "0.08em" }}>
            TRIVIADLE #{state.puzzle_id}
          </span>
          <span className="mono" style={{ fontSize: 11, color: win ? "var(--accent)" : "var(--present)", letterSpacing: "0.08em" }}>
            {scoreDisplay}
          </span>
        </div>
        <ShareGrid rows={shareRows} size={win ? 40 : 34} />
        <div style={{ fontSize: 12, color: "var(--muted-2)" }}>Spoiler-free — just your path to the answer.</div>
      </div>

      <div className="center" style={{ gap: 8, fontSize: 13, color: "var(--muted)" }}>
        <span>Next puzzle in</span>
        <span className="mono" style={{ fontWeight: 700, color: "var(--text)" }}>{countdown}</span>
      </div>

      <div style={{ display: "flex", gap: 10 }}>
        <button type="button" className="btn btn-primary" style={{ flex: 1.4 }} onClick={share}>
          <ShareIcon /> Share
        </button>
        {win ? (
          <button type="button" className="btn btn-secondary" style={{ flex: 1 }} onClick={copy}>
            <CopyIcon /> {copied ? "Copied" : "Copy"}
          </button>
        ) : (
          <button type="button" className="btn btn-secondary" style={{ flex: 1 }} onClick={onPractice}>
            Practice
          </button>
        )}
      </div>
    </Modal>
  );
}
