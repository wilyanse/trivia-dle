/* Typed contract for the Triviadle backend, hand-mirrored from
   apps/backend/openapi.json (Triviadle API 0.1.0). Kept as a plain module
   instead of a codegen'd client to avoid pulling in a heavy generator — the
   surface is small and stable. If the OpenAPI spec changes, update here. */

export type LetterState = "correct" | "present" | "absent";
export type WordCell = "g" | "y" | "x";
export type GameStatus = "in_progress" | "won" | "lost";

/** One graded (or free-form) guess. `letter_states` / `word_cells` are null for
 *  the free-form guess 1; populated per judged core-letter for guesses 2–5. */
export interface GuessView {
  guess_number: number; // 1..5
  text: string;
  letter_states: LetterState[] | null;
  word_cells: WordCell[] | null;
  correct: boolean;
}

/** Full state of today's game. The answer is NEVER present until terminal. */
export interface DailyState {
  date: string; // ISO date (UTC day)
  puzzle_id: number;
  question: string;
  category: string | null;
  difficulty: string | null;
  status: GameStatus;
  /** Next guess to play (1..5), clamped at 5 when done. */
  guess_number: number;
  guesses_allowed: number;
  guesses_remaining: number;

  // Grid structure — revealed only AFTER guess 1 (null before).
  word_count: number | null;
  lens: number[] | null;
  article: string | null;
  /** Per word: '_' marks a judged letter slot, any other char is a pre-filled literal. */
  word_templates: string[] | null;

  clues: string[]; // unlocked so far
  guesses: GuessView[];

  // Populated only on terminal status (won/lost).
  answer: string | null;

  next_puzzle_utc: string; // ISO datetime
  attribution: string | null;
}

export interface UserView {
  id: number;
  email: string | null;
  display_name: string | null;
  is_guest: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string | null;
  token_type: string;
  user: UserView;
}

export interface GuestTokenResponse {
  access_token: string;
  token_type: string;
  user: UserView;
}

export interface StatsView {
  played: number;
  wins: number;
  win_pct: number;
  current_streak: number;
  max_streak: number;
  /** keyed "1".."5" for wins-by-guess and "X" for losses (backend-defined keys). */
  guess_distribution: Record<string, number>;
  last_played_date: string | null;
}

export interface GuessRequest {
  guess: string;
}

// --------------------------------------------------------------------------- practice
/** A practice round. Same shape as DailyState minus the daily-only fields, plus an
 *  opaque session id. Separate stats — never affects the daily streak. */
export interface PracticeState {
  session_id: string;
  question: string;
  category: string | null;
  difficulty: string | null;
  status: GameStatus;
  guess_number: number;
  guesses_allowed: number;
  guesses_remaining: number;
  word_count: number | null;
  lens: number[] | null;
  article: string | null;
  word_templates: string[] | null;
  clues: string[];
  guesses: GuessView[];
  answer: string | null;
  attribution: string | null;
}

export interface PracticeStartRequest {
  category?: string | null;
  allow_repeats?: boolean | null;
}

// --------------------------------------------------------------------------- profile
export interface MeView {
  id: number;
  email: string | null;
  display_name: string | null;
  is_guest: boolean;
  allow_repeats: boolean;
  categories: string[]; // opted-in category names
}

export interface MeUpdateRequest {
  display_name?: string | null;
  allow_repeats?: boolean | null;
  categories?: string[] | null;
}

export interface CategoryView {
  name: string;
  count: number;
}

// --------------------------------------------------------------------------- topics
export type TopicStatus = "queued" | "generating" | "live";

export interface TopicOptionView {
  id: number;
  name: string;
  votes: number;
  status: TopicStatus;
  voted: boolean;
}

export interface TopicPollView {
  poll: TopicOptionView[];
  total_votes: number;
}

export interface TopicRequestBody {
  text: string;
}
export interface SignupRequest {
  email: string;
  password: string;
  display_name?: string | null;
}
export interface LoginRequest {
  email: string;
  password: string;
}
export interface RefreshRequest {
  refresh_token: string;
}
export interface MergeRequest {
  guest_token: string;
}
