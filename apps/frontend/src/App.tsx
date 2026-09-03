import { useCallback, useEffect, useState } from "react";
import { Routes, Route, Navigate, useLocation, Link } from "react-router-dom";
import { Header } from "./components/Header";
import { BottomNav } from "./components/BottomNav";
import { StatsModal } from "./components/StatsModal";
import { DailyGame, type TodaySummary } from "./screens/DailyGame";
import { Practice } from "./screens/Practice";
import { Topics } from "./screens/Topics";
import { Settings } from "./screens/Settings";
import { Auth } from "./screens/Auth";
import { buildShareText } from "./game/logic";
import { useCountdown } from "./hooks";
import { useAuth } from "./auth";
import * as api from "./api/client";
import type { StatsView } from "./api/types";

const DONATE_URL = import.meta.env.VITE_DONATE_URL ?? "https://ko-fi.com/";

export default function App() {
  const location = useLocation();
  const countdown = useCountdown();
  const { session, isAuthenticated, user, logout } = useAuth();

  const [stats, setStats] = useState<StatsView | null>(null);
  const [statsLoading, setStatsLoading] = useState(false);
  const [statsError, setStatsError] = useState<string | null>(null);
  const [today, setToday] = useState<TodaySummary | null>(null);
  const [statsOpen, setStatsOpen] = useState(false);

  const fetchStats = useCallback(async () => {
    // Stats require an identity; a brand-new anonymous visitor just sees zeros.
    if (!session) {
      setStats(null);
      setStatsError(null);
      return;
    }
    setStatsLoading(true);
    setStatsError(null);
    try {
      setStats(await api.getStats());
    } catch (e) {
      setStatsError(e instanceof Error ? e.message : "Couldn't load your stats.");
    } finally {
      setStatsLoading(false);
    }
  }, [session]);

  // (Re)load stats on mount and whenever the identity changes (guest → account).
  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  const onComplete = useCallback((summary: TodaySummary) => {
    setToday(summary);
    fetchStats();
  }, [fetchStats]);

  const shareToday = async () => {
    if (!today) return;
    const text = buildShareText(today.puzzleNumber, today.shareRows, today.scoreLabel);
    if (navigator.share) {
      try { await navigator.share({ text }); return; } catch { /* fall through */ }
    }
    try { await navigator.clipboard.writeText(text); } catch { /* ignore */ }
  };

  const isAuth = location.pathname === "/login";

  return (
    <div className="app-shell">
      {!isAuth && <Header streak={stats?.current_streak ?? 0} onOpenStats={() => setStatsOpen(true)} />}

      <main className="page">
        <Routes>
          <Route path="/" element={<DailyGame onComplete={onComplete} />} />
          <Route path="/practice" element={<Practice />} />
          <Route path="/topics" element={<Topics />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/login" element={<Auth />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      {!isAuth && <BottomNav />}

      {!isAuth && (
        <footer style={{ borderTop: "1px solid var(--border)", padding: "20px", marginTop: 8 }}>
          <div
            className="container"
            style={{ display: "flex", flexWrap: "wrap", gap: 14, alignItems: "center", justifyContent: "space-between" }}
          >
            <span style={{ fontSize: 12, color: "var(--muted-2)" }}>
              Questions via Open Trivia DB (CC BY-SA 4.0). Resets 00:00 UTC.
            </span>
            <div style={{ display: "flex", gap: 18, alignItems: "center" }}>
              {isAuthenticated ? (
                <button
                  type="button"
                  onClick={logout}
                  style={{ fontSize: 13, fontWeight: 600, color: "var(--muted)", background: "none", border: "none", cursor: "pointer" }}
                >
                  Log out{user?.display_name ? ` (${user.display_name})` : ""}
                </button>
              ) : (
                <Link to="/login" style={{ fontSize: 13, fontWeight: 600, color: "var(--muted)" }}>Log in</Link>
              )}
              <a
                href={DONATE_URL}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  display: "inline-flex", alignItems: "center", gap: 8, fontSize: 13, fontWeight: 700,
                  color: "var(--accent)", padding: "8px 14px", borderRadius: 12, background: "var(--accent-soft)",
                }}
              >
                ☕ Buy me a coffee
              </a>
            </div>
          </div>
        </footer>
      )}

      {statsOpen && (
        <StatsModal
          stats={stats}
          loading={statsLoading}
          error={statsError}
          onRetry={fetchStats}
          countdown={countdown}
          highlightGuess={today?.won ? today.winningGuess : null}
          onClose={() => setStatsOpen(false)}
          onShare={today ? shareToday : undefined}
        />
      )}
    </div>
  );
}
