import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Logo } from "../components/Header";
import { UserIcon, EyeIcon } from "../components/icons";
import { Spinner } from "../components/states";
import { useAuth } from "../auth";
import { ApiError } from "../api/client";

type Mode = "signup" | "login";

export function Auth() {
  const navigate = useNavigate();
  const { signup, login, ensureIdentity } = useAuth();
  const [mode, setMode] = useState<Mode>("signup");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [busy, setBusy] = useState<"submit" | "guest" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    if (busy) return;
    setError(null);
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    if (mode === "signup" && password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setBusy("submit");
    try {
      if (mode === "signup") await signup(email.trim(), password, displayName);
      else await login(email.trim(), password);
      navigate("/");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(null);
    }
  };

  const playAsGuest = async () => {
    if (busy) return;
    setError(null);
    setBusy("guest");
    try {
      await ensureIdentity();
      navigate("/");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't start a guest session.");
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="container" style={{ maxWidth: 420, padding: "40px 20px 60px" }}>
      <div className="stack" style={{ alignItems: "center", gap: 10, marginBottom: 26 }}>
        <Logo size={56} font={26} />
        <div style={{ fontSize: 14, color: "var(--muted)", textAlign: "center" }}>
          One question a day. Keep your streak alive.
        </div>
      </div>

      <div className="segmented" style={{ marginBottom: 22 }}>
        <button data-active={mode === "signup"} onClick={() => { setMode("signup"); setError(null); }}>Sign up</button>
        <button data-active={mode === "login"} onClick={() => { setMode("login"); setError(null); }}>Log in</button>
      </div>

      <form className="stack" style={{ gap: 14 }} onSubmit={(e) => { e.preventDefault(); submit(); }}>
        {mode === "signup" && (
          <div className="field">
            <label htmlFor="display-name">Display name <span style={{ color: "var(--faint)", fontWeight: 400 }}>(optional)</span></label>
            <input id="display-name" className="input" placeholder="Alex" value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
          </div>
        )}
        <div className="field">
          <label htmlFor="email">Email</label>
          <input id="email" className="input" type="email" autoComplete="email" placeholder="you@triviadle.app" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div className="field">
          <div className="spread">
            <label htmlFor="password">Password</label>
            {mode === "signup" && <span style={{ fontSize: 12, color: "var(--faint)" }}>Min 8 characters</span>}
          </div>
          <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
            <input
              id="password"
              className="input"
              style={{ flex: 1, paddingRight: 44 }}
              type={showPw ? "text" : "password"}
              autoComplete={mode === "signup" ? "new-password" : "current-password"}
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <button
              type="button"
              aria-label={showPw ? "Hide password" : "Show password"}
              onClick={() => setShowPw((s) => !s)}
              style={{ position: "absolute", right: 12, background: "none", border: "none", cursor: "pointer", color: "var(--muted-2)", display: "flex" }}
            >
              <EyeIcon />
            </button>
          </div>
        </div>

        {error && (
          <div role="alert" style={{ fontSize: 13, color: "var(--danger)", background: "var(--danger-bg)", padding: "10px 14px", borderRadius: 12 }}>
            {error}
          </div>
        )}

        <button type="submit" className="btn btn-primary btn-block" style={{ marginTop: 6 }} disabled={busy !== null}>
          {busy === "submit" ? <Spinner size={18} /> : mode === "signup" ? "Create account" : "Log in"}
        </button>
      </form>

      <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "20px 0" }}>
        <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
        <span style={{ fontSize: 12, color: "var(--faint)" }}>or</span>
        <div style={{ flex: 1, height: 1, background: "var(--border)" }} />
      </div>

      <button type="button" className="btn btn-secondary btn-block" onClick={playAsGuest} disabled={busy !== null}>
        {busy === "guest" ? <Spinner size={18} /> : <><UserIcon /> Play as guest</>}
      </button>
      <div style={{ fontSize: 12, color: "var(--faint)", textAlign: "center", marginTop: 14, lineHeight: 1.5 }}>
        Guests can play the daily — sign up anytime to save your streak &amp; stats.
      </div>
    </div>
  );
}
