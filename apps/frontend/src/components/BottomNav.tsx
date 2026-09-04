import { NavLink } from "react-router-dom";
import { HomeIcon, TargetIcon, ListIcon, GearIcon } from "./icons";

const tabs = [
  { to: "/", label: "Daily", icon: HomeIcon, end: true },
  { to: "/practice", label: "Practice", icon: TargetIcon, end: false },
  { to: "/topics", label: "Topics", icon: ListIcon, end: false },
  { to: "/settings", label: "Settings", icon: GearIcon, end: false },
] as const;

export function BottomNav() {
  return (
    <nav className="bottom-nav only-mobile" aria-label="Main navigation">
      {tabs.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          className={({ isActive }) => `bottom-nav-tab${isActive ? " active" : ""}`}
        >
          <Icon size={22} />
          <span>{label}</span>
        </NavLink>
      ))}
    </nav>
  );
}
