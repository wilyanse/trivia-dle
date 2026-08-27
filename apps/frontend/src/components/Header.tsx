import { NavLink } from "react-router-dom";
import { useTheme } from "../theme";
import { StatsIcon, SunIcon, MoonIcon, UserIcon } from "./icons";
import { useAuth } from "../auth";
import type { UserView } from "../api/types";

/** Two-letter initials for a signed-in account, or null for guests/anon. */
function initialsOf(user: UserView | null): string | null {
  if (!user || user.is_guest) return null;
  const name = user.display_name?.trim();
  if (name) return name.split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  if (user.email) return user.email[0].toUpperCase();
  return null;
}

export function Logo({ size = 30, font = 21 }: { size?: number; font?: number }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
      <div
        style={{
          width: size,
          height: size,
          borderRadius: Math.round(size * 0.33),
          background: "var(--accent)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          color: "var(--accent-on)",
          fontWeight: 800,
          fontSize: Math.round(size * 0.56),
        }}
      >
        T
      </div>
      <span style={{ fontWeight: 800, fontSize: font, letterSpacing: "-0.01em" }}>
        Trivi<span style={{ color: "var(--accent)" }}>adle</span>
      </span>
    </div>
  );
}

const linkStyle = ({ isActive }: { isActive: boolean }) => ({
  fontSize: 15,
  fontWeight: 600,
  color: isActive ? "var(--text)" : "var(--muted)",
});

export interface HeaderProps {
  streak: number;
  onOpenStats: () => void;
}

export function Header({ streak, onOpenStats }: HeaderProps) {
  const { theme, toggle } = useTheme();
  const { user } = useAuth();
  const initials = initialsOf(user);
  return (
    <header
      style={{
        height: 64,
        borderBottom: "1px solid var(--border)",
        background: "var(--surface)",
        position: "sticky",
        top: 0,
        zIndex: 10,
      }}
    >
      <div
        className="container"
        style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16 }}
      >
        <NavLink to="/" aria-label="Triviadle home" style={{ color: "inherit" }}>
          <Logo />
        </NavLink>

        <nav style={{ display: "flex", gap: 24 }} className="hide-mobile">
          <NavLink to="/" style={linkStyle} end>Daily</NavLink>
          <NavLink to="/practice" style={linkStyle}>Practice</NavLink>
          <NavLink to="/topics" style={linkStyle}>Topics</NavLink>
          <NavLink to="/settings" style={linkStyle}>Settings</NavLink>
        </nav>

        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {streak > 0 && (
            <span className="chip chip-streak hide-mobile">{streak} day streak</span>
          )}
          <button
            type="button"
            onClick={toggle}
            aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}
            style={iconBtn}
          >
            {theme === "light" ? <MoonIcon /> : <SunIcon />}
          </button>
          <button type="button" onClick={onOpenStats} aria-label="Statistics" style={iconBtn}>
            <StatsIcon size={20} />
          </button>
          <NavLink
            to="/settings"
            aria-label={initials ? "Account settings" : "Sign in or settings"}
            title={user && !user.is_guest ? (user.display_name ?? user.email ?? "Account") : "Guest"}
            style={{
              width: 34,
              height: 34,
              borderRadius: "50%",
              background: "var(--accent-soft)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "var(--accent)",
              fontWeight: 700,
              fontSize: 13,
            }}
          >
            {initials ?? <UserIcon size={18} />}
          </NavLink>
        </div>
      </div>
    </header>
  );
}

const iconBtn = {
  background: "transparent",
  border: "none",
  cursor: "pointer",
  color: "var(--muted)",
  display: "flex",
  padding: 6,
  borderRadius: 10,
} as const;
