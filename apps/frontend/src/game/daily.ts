/* Local persistence for the daily game (FE-006).

   The server is authoritative for game state (the guest/account token ties the
   browser to its play), but we also cache the latest DailyState keyed by UTC date
   so the board paints instantly on reload and a finished daily stays locked even
   before the network responds. Keyed by date so a new day never shows stale data. */

import type { DailyState, GameStatus, GuessView, WordCell } from "../api/types";

/** The subset of game state the share/score helpers need — satisfied by both
 *  DailyState and PracticeState. */
interface Scorable {
  status: GameStatus;
  guesses: GuessView[];
  word_count?: number | null;
}

const INDEX_KEY = "triviadle:daily:index";
const slot = (date: string) => `triviadle:daily:${date}`;

export function cacheDaily(state: DailyState): void {
  try {
    localStorage.setItem(slot(state.date), JSON.stringify(state));
    localStorage.setItem(INDEX_KEY, state.date);
  } catch {
    /* ignore storage failures */
  }
}

/** Read the most recently cached daily (for instant paint on reload). */
export function readLastCachedDaily(): DailyState | null {
  try {
    const date = localStorage.getItem(INDEX_KEY);
    if (!date) return null;
    const raw = localStorage.getItem(slot(date));
    return raw ? (JSON.parse(raw) as DailyState) : null;
  } catch {
    return null;
  }
}

export const isTerminal = (s: DailyState): boolean => s.status === "won" || s.status === "lost";

/** The guess number that won the game, if any. */
export function winningGuessNumber(state: Scorable): number | null {
  const g = state.guesses.find((x) => x.correct);
  return g ? g.guess_number : null;
}

/** Spoiler-free word-level share rows (one cell per word, per graded guess).
 *  A win on the free-form guess 1 has no per-word cells, so synthesize an
 *  all-green row of the revealed word count. */
export function shareRowsFor(state: Scorable): WordCell[][] {
  const graded = state.guesses.filter((g) => g.word_cells).map((g) => g.word_cells as WordCell[]);
  if (state.status === "won" && graded.length === 0) {
    return [Array(Math.max(1, state.word_count ?? 1)).fill("g")];
  }
  return graded;
}

/** "n/5" for a win, "X/5" for a loss. */
export function scoreLabel(state: Scorable): string {
  if (state.status === "won") return `${winningGuessNumber(state) ?? state.guesses.length}/5`;
  return "X/5";
}
