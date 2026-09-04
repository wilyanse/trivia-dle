import type { GuessView } from "../api/types";
import { coreLetters } from "./logic";

const KEY = "triviadle:hard_mode";

export function getHardMode(): boolean {
  try {
    return localStorage.getItem(KEY) === "true";
  } catch {
    return false;
  }
}

export function setHardMode(on: boolean): void {
  try {
    localStorage.setItem(KEY, String(on));
  } catch {}
}

export interface HardModeConstraints {
  locked: (string | null)[];
  required: Map<string, number>;
}

/** Derive locked positions and required-letter counts from all graded guesses. */
export function computeConstraints(guesses: GuessView[]): HardModeConstraints | null {
  const graded = guesses.filter((g) => g.letter_states);
  if (graded.length === 0) return null;

  const n = graded[0].letter_states!.length;
  const locked: (string | null)[] = new Array(n).fill(null);
  const required = new Map<string, number>();

  for (const g of graded) {
    const core = coreLetters(g.text);
    const perGuess = new Map<string, number>();

    for (let i = 0; i < n; i++) {
      const letter = core[i];
      const state = g.letter_states![i];
      if (state === "correct") {
        locked[i] = letter;
        perGuess.set(letter, (perGuess.get(letter) ?? 0) + 1);
      } else if (state === "present") {
        perGuess.set(letter, (perGuess.get(letter) ?? 0) + 1);
      }
    }

    for (const [letter, count] of perGuess) {
      required.set(letter, Math.max(required.get(letter) ?? 0, count));
    }
  }

  return { locked, required };
}

/** Merge user-typed letters into unlocked positions, producing a full core string. */
export function mergeWithLocked(userInput: string, locked: (string | null)[]): string {
  let result = "";
  let ui = 0;
  for (const slot of locked) {
    result += slot ?? (userInput[ui++] ?? "");
  }
  return result;
}

/** Validate that a full guess satisfies hard-mode required-letter counts. */
export function validateHardMode(
  fullGuess: string,
  constraints: HardModeConstraints,
): string | null {
  const counts = new Map<string, number>();
  for (const ch of fullGuess) {
    counts.set(ch, (counts.get(ch) ?? 0) + 1);
  }

  for (const [letter, needed] of constraints.required) {
    if ((counts.get(letter) ?? 0) < needed) {
      return `Hard mode: guess must include ${letter}${needed > 1 ? ` (×${needed})` : ""}`;
    }
  }

  return null;
}
