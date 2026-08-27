/* Client-side render + share helpers for the daily game.

   Grading is SERVER-AUTHORITATIVE (see src/api): the client never grades a guess
   and never knows the answer until the server returns it in DailyState.answer at
   game end. This module only turns the server's states into pixels and share text. */

import type { LetterState, WordCell } from "../api/types";

export type { LetterState, WordCell };

/** Grid structure revealed by the server after guess 1. */
export interface Structure {
  lens: number[];
  article: string | null;
  /** per word: '_' = judged letter slot, any other char = pre-filled literal. */
  templates: string[];
}

/** Split a flat per-letter array into per-word chunks by judged-letter counts. */
export function chunkByWords<T>(flat: T[], lens: number[]): T[][] {
  const out: T[][] = [];
  let i = 0;
  for (const l of lens) {
    out.push(flat.slice(i, i + l));
    i += l;
  }
  return out;
}

/** Judged letters of a guess's text: alpha-only, uppercased. Mirrors the
 *  backend's extract_core so a stored guess renders onto its '_' slots exactly. */
export function coreLetters(text: string): string {
  return text.replace(/[^a-zA-Z]/g, "").toUpperCase();
}

/** Best keyboard state per letter across the graded grid guesses. */
export function keyboardFromGuesses(
  guesses: { text: string; letter_states: LetterState[] | null }[],
): Record<string, LetterState> {
  const rank: Record<LetterState, number> = { correct: 3, present: 2, absent: 1 };
  const kb: Record<string, LetterState> = {};
  for (const g of guesses) {
    if (!g.letter_states) continue;
    const core = coreLetters(g.text);
    for (let i = 0; i < g.letter_states.length; i++) {
      const c = core[i];
      const s = g.letter_states[i];
      if (!c || !s) continue;
      if (!kb[c] || rank[s] > rank[kb[c]]) kb[c] = s;
    }
  }
  return kb;
}

export const SHARE_EMOJI: Record<WordCell, string> = { g: "🟩", y: "🟨", x: "⬛" };

export function buildShareText(
  puzzleNumber: number,
  rows: WordCell[][],
  result: "win" | "lose",
): string {
  const score = result === "win" ? `${rows.length}/5` : "X/5";
  const grid = rows.map((r) => r.map((c) => SHARE_EMOJI[c]).join("")).join("\n");
  return `Triviadle #${puzzleNumber}  ${score}\n${grid}\ntriviadle.app`;
}
