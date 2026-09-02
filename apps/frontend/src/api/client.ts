/* Thin typed fetch client for the Triviadle backend (FE-011).

   Base URL comes from VITE_API_BASE_URL; when unset we call same-origin `/api/*`
   (the shape the CDN/`/api` routing expects in prod, and the Vite dev server
   proxies to the backend). The bearer token is attached from the token store, so
   grading stays fully server-authoritative — the client never sees the answer
   until the server puts it in `DailyState.answer` at game end. */

import { getSession, setSession, getAccessToken } from "./tokens";
import type {
  CategoryView,
  DailyState,
  GuestTokenResponse,
  LoginRequest,
  MeUpdateRequest,
  MeView,
  PracticeStartRequest,
  PracticeState,
  SignupRequest,
  StatsView,
  TokenResponse,
  TopicPollView,
} from "./types";

const BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean; // attach bearer token (default true)
  retryOnAuth?: boolean; // internal: allow one refresh+retry
}

/** Pull a human message out of a FastAPI error body (`detail` string or list). */
function messageFromBody(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length) {
      const first = detail[0] as { msg?: string };
      if (first?.msg) return first.msg;
    }
  }
  return fallback;
}

let refreshInFlight: Promise<boolean> | null = null;

/** Try to refresh the access token once, single-flighted across callers. */
async function tryRefresh(): Promise<boolean> {
  const session = getSession();
  if (!session?.refreshToken) return false;
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${BASE}/api/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: session.refreshToken }),
        });
        if (!res.ok) return false;
        const data = (await res.json()) as TokenResponse;
        setSession({
          accessToken: data.access_token,
          refreshToken: data.refresh_token ?? session.refreshToken,
          user: data.user,
        });
        return true;
      } catch {
        return false;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, auth = true, retryOnAuth = true } = opts;
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth ? getAccessToken() : null;
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }

  // Refresh-and-retry once on an expired token; if the identity can't be
  // recovered, drop it so the app falls back to anonymous and re-mints a guest
  // (self-heals a stale/invalidated token in localStorage).
  if (res.status === 401 && auth) {
    if (retryOnAuth && (await tryRefresh())) {
      return request<T>(path, { ...opts, retryOnAuth: false });
    }
    setSession(null);
  }

  if (res.status === 204) return undefined as T;

  let data: unknown = null;
  const text = await res.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (!res.ok) {
    throw new ApiError(res.status, messageFromBody(data, `Request failed (${res.status})`));
  }
  return data as T;
}

// --------------------------------------------------------------------------- daily
export const getDaily = () => request<DailyState>("/api/daily");
export const postGuess = (guess: string) =>
  request<DailyState>("/api/daily/guess", { method: "POST", body: { guess } });

// --------------------------------------------------------------------------- auth
export const createGuest = () =>
  request<GuestTokenResponse>("/api/auth/guest", { method: "POST", auth: false });

/** Sign up. If a guest token is attached, the backend upgrades the guest in
 *  place, so plays/stats carry over automatically. */
export const signup = (body: SignupRequest) =>
  request<TokenResponse>("/api/auth/signup", { method: "POST", body });

export const login = (body: LoginRequest) =>
  request<TokenResponse>("/api/auth/login", { method: "POST", body, auth: false });

/** Merge a guest's history into the now-authenticated account. */
export const mergeGuest = (guestToken: string) =>
  request<TokenResponse>("/api/auth/merge", {
    method: "POST",
    body: { guest_token: guestToken },
  });

// --------------------------------------------------------------------------- stats
export const getStats = () => request<StatsView>("/api/stats");

// --------------------------------------------------------------------------- practice
export const startPractice = (body: PracticeStartRequest = {}) =>
  request<PracticeState>("/api/practice", { method: "POST", body });
export const getPractice = (sessionId: string) =>
  request<PracticeState>(`/api/practice/${encodeURIComponent(sessionId)}`);
export const practiceGuess = (sessionId: string, guess: string) =>
  request<PracticeState>(`/api/practice/${encodeURIComponent(sessionId)}/guess`, {
    method: "POST",
    body: { guess },
  });

// --------------------------------------------------------------------------- profile
export const getMe = () => request<MeView>("/api/me");
export const updateMe = (body: MeUpdateRequest) =>
  request<MeView>("/api/me", { method: "PATCH", body });
export const getCategories = () => request<CategoryView[]>("/api/categories", { auth: false });

// --------------------------------------------------------------------------- topics
// Sends the bearer token when signed in so per-user `voted` flags survive a
// reload/tab-switch; the endpoint is OptionalUser, so anonymous callers still work.
export const getTopics = () => request<TopicPollView>("/api/topics");
export const requestTopic = (text: string) =>
  request<TopicPollView>("/api/topics", { method: "POST", body: { text } });
export const voteTopic = (optionId: number) =>
  request<TopicPollView>(`/api/topics/${optionId}/vote`, { method: "POST" });
export const unvoteTopic = (optionId: number) =>
  request<TopicPollView>(`/api/topics/${optionId}/vote`, { method: "DELETE" });
