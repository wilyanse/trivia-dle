/* Auth token store. Single source of truth for the caller's identity (guest or
   account), persisted to localStorage so a returning visitor resumes the same
   server-side game. The API client reads from here to attach the bearer token;
   the auth context subscribes to re-render on change. */

import type { UserView } from "./types";

export interface AuthSession {
  accessToken: string;
  refreshToken: string | null;
  user: UserView;
}

const STORAGE_KEY = "triviadle:auth";

let session: AuthSession | null = load();
const listeners = new Set<(s: AuthSession | null) => void>();

function load(): AuthSession | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as AuthSession;
    if (parsed && typeof parsed.accessToken === "string" && parsed.user) return parsed;
  } catch {
    /* corrupt / unavailable storage — start anonymous */
  }
  return null;
}

export function getSession(): AuthSession | null {
  return session;
}

export function getAccessToken(): string | null {
  return session?.accessToken ?? null;
}

export function setSession(next: AuthSession | null): void {
  session = next;
  try {
    if (next) localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    else localStorage.removeItem(STORAGE_KEY);
  } catch {
    /* ignore storage failures (private mode etc.) */
  }
  for (const l of listeners) l(session);
}

export function subscribe(fn: (s: AuthSession | null) => void): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}
