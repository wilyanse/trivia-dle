import { describe, it, expect } from "vitest";
import { buildShareText } from "./logic";
import { scoreLabel, shareRowsFor } from "./daily";
import type { GameStatus, GuessView } from "../api/types";

/** Minimal Scorable fixture. Guess 1 is free-form (no word_cells); graded
 *  guesses carry word_cells. This mirrors the real server shape that made the
 *  shared score under-report by one on wins after guess 1. */
function game(status: GameStatus, guesses: GuessView[], word_count = 2) {
  return { status, guesses, word_count };
}

const freeform = (correct: boolean): GuessView => ({
  guess_number: 1,
  text: "an early guess",
  letter_states: null,
  word_cells: null,
  correct,
});

const graded = (n: number, cells: ("g" | "y" | "x")[], correct: boolean): GuessView => ({
  guess_number: n,
  text: "later guess",
  letter_states: null,
  word_cells: cells,
  correct,
});

describe("scoreLabel + buildShareText", () => {
  it("win on guess 3 → 3/5 with two spoiler-free rows (regression: was 2/5)", () => {
    // Guess 1 wrong (free-form), guesses 2–3 graded, guess 3 wins.
    const state = game("won", [
      freeform(false),
      graded(2, ["x", "y"], false),
      graded(3, ["g", "g"], true),
    ]);

    const label = scoreLabel(state);
    expect(label).toBe("3/5");

    const rows = shareRowsFor(state);
    expect(rows).toHaveLength(2); // only the two graded guesses

    const text = buildShareText(1, rows, label);
    // Score in the shared text must equal the modal's label, not rows.length.
    expect(text.startsWith("Triviadle #1  3/5\n")).toBe(true);
    expect(text.endsWith("\ntriviadle.app")).toBe(true);
    expect(text).toBe("Triviadle #1  3/5\n⬛🟨\n🟩🟩\ntriviadle.app");
  });

  it("loss → X/5", () => {
    const state = game("lost", [
      freeform(false),
      graded(2, ["x", "x"], false),
      graded(3, ["y", "x"], false),
      graded(4, ["g", "x"], false),
      graded(5, ["g", "y"], false),
    ]);

    const label = scoreLabel(state);
    expect(label).toBe("X/5");

    const text = buildShareText(1, shareRowsFor(state), label);
    expect(text.startsWith("Triviadle #1  X/5\n")).toBe(true);
    expect(text.endsWith("\ntriviadle.app")).toBe(true);
  });

  it("win on guess 1 → 1/5 (free-form win synthesizes one all-green row)", () => {
    const state = game("won", [freeform(true)]);
    expect(scoreLabel(state)).toBe("1/5");

    const rows = shareRowsFor(state);
    expect(rows).toHaveLength(1);
    expect(buildShareText(1, rows, scoreLabel(state))).toBe("Triviadle #1  1/5\n🟩🟩\ntriviadle.app");
  });
});
