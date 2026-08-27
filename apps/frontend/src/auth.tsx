/* Auth context (FE-008). Wraps the token store with the high-level flows the UI
   needs: lazily minting a guest identity, signing up (guest upgraded in place),
   logging in (guest history merged into the account), and logging out.

   Guest play always works: identity is created on demand, and the guest token in
   localStorage is what lets a returning visitor resume their server-side game. */

import { createContext, useContext, useMemo, useSyncExternalStore, type ReactNode } from "react";
import * as api from "./api/client";
import { getSession, setSession, subscribe, type AuthSession } from "./api/tokens";
import type { UserView } from "./api/types";

interface AuthContextValue {
  session: AuthSession | null;
  user: UserView | null;
  isAuthenticated: boolean; // signed-in account (not a guest)
  isGuest: boolean;
  /** Ensure some identity exists (mints a guest if needed); returns it. */
  ensureIdentity: () => Promise<AuthSession>;
  signup: (email: string, password: string, displayName?: string) => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const session = useSyncExternalStore(subscribe, getSession, getSession);

  const value = useMemo<AuthContextValue>(() => {
    return {
      session,
      user: session?.user ?? null,
      isAuthenticated: !!session?.user && !session.user.is_guest,
      isGuest: !!session?.user?.is_guest,

      ensureIdentity: async () => {
        const current = getSession();
        if (current) return current;
        const res = await api.createGuest();
        const next: AuthSession = {
          accessToken: res.access_token,
          refreshToken: null,
          user: res.user,
        };
        setSession(next);
        return next;
      },

      signup: async (email, password, displayName) => {
        // A guest token in the store is attached automatically, so the backend
        // upgrades the guest in place and its plays/stats carry over.
        const res = await api.signup({
          email,
          password,
          display_name: displayName?.trim() ? displayName.trim() : null,
        });
        setSession({
          accessToken: res.access_token,
          refreshToken: res.refresh_token ?? null,
          user: res.user,
        });
      },

      login: async (email, password) => {
        const prev = getSession();
        const guestToken = prev?.user.is_guest ? prev.accessToken : null;
        const res = await api.login({ email, password });
        setSession({
          accessToken: res.access_token,
          refreshToken: res.refresh_token ?? null,
          user: res.user,
        });
        // Bring the guest's progress into the account (best-effort).
        if (guestToken) {
          try {
            const merged = await api.mergeGuest(guestToken);
            setSession({
              accessToken: merged.access_token,
              refreshToken: merged.refresh_token ?? null,
              user: merged.user,
            });
          } catch {
            /* merge is non-fatal — the account is already logged in */
          }
        }
      },

      logout: () => setSession(null),
    };
  }, [session]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
