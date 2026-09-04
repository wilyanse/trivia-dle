/* Inline SVG icons (stroke = currentColor), ported from the design. */
import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement> & { size?: number };
const base = (size: number): SVGProps<SVGSVGElement> => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round",
  strokeLinejoin: "round",
});

export const StatsIcon = ({ size = 21, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M4 20V11M10 20V5M16 20v-6M21 20H3" /></svg>
);
export const ListIcon = ({ size = 21, ...p }: P) => (
  <svg {...base(size)} {...p}>
    <path d="M3 6h9M17 6h4M3 12h4M12 12h9M3 18h13M20 18h1" />
    <circle cx="14.5" cy="6" r="2" fill="currentColor" stroke="none" />
    <circle cx="9" cy="12" r="2" fill="currentColor" stroke="none" />
    <circle cx="17.5" cy="18" r="2" fill="currentColor" stroke="none" />
  </svg>
);
export const ShareIcon = ({ size = 18, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M4 12v7a1 1 0 001 1h14a1 1 0 001-1v-7M12 3v13M8 7l4-4 4 4" /></svg>
);
export const CopyIcon = ({ size = 17, ...p }: P) => (
  <svg {...base(size)} {...p}><rect x="9" y="9" width="11" height="11" rx="2" /><path d="M5 15V5a2 2 0 012-2h10" /></svg>
);
export const CheckIcon = ({ size = 18, ...p }: P) => (
  <svg {...base(size)} strokeWidth={3} {...p}><path d="M5 13l4 4L19 7" /></svg>
);
export const CloseIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M6 6l12 12M18 6L6 18" /></svg>
);
export const LockIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 018 0v4" /></svg>
);
export const EyeIcon = ({ size = 20, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
);
export const RefreshIcon = ({ size = 17, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M3 12a9 9 0 019-9 9 9 0 016.7 3L21 8M21 3v5h-5" /></svg>
);
export const UserIcon = ({ size = 19, ...p }: P) => (
  <svg {...base(size)} {...p}><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 3.5-6 8-6s8 2 8 6" /></svg>
);
export const ChevronRight = ({ size = 20, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M9 6l6 6-6 6" /></svg>
);
export const ArrowUp = ({ size = 16, ...p }: P) => (
  <svg {...base(size)} strokeWidth={2.4} {...p}><path d="M12 5v14M5 12l7-7 7 7" /></svg>
);
export const AlertIcon = ({ size = 34, ...p }: P) => (
  <svg {...base(size)} strokeWidth={2.5} {...p}><path d="M12 8v5" /><circle cx="12" cy="16.5" r="0.5" fill="currentColor" /><path d="M10.3 3.9L2.4 18a2 2 0 001.7 3h15.8a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z" /></svg>
);
export const GlobeIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><circle cx="12" cy="12" r="9" /><path d="M12 3a15 15 0 010 18M3 12h18" /></svg>
);
export const FilmIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M7 5v14M17 5v14M3 9h4M17 9h4M3 15h4M17 15h4" /></svg>
);
export const FlaskIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M9 3v6l-5 9a2 2 0 002 3h12a2 2 0 002-3l-5-9V3" /><path d="M8 3h8" /></svg>
);
export const SunIcon = ({ size = 20, ...p }: P) => (
  <svg {...base(size)} {...p}><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></svg>
);
export const MoonIcon = ({ size = 20, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z" /></svg>
);
export const HomeIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><path d="M3 10.5L12 3l9 7.5V20a1 1 0 01-1 1H4a1 1 0 01-1-1z" /><path d="M9 21V14h6v7" /></svg>
);
export const TargetIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1" fill="currentColor" stroke="none" /></svg>
);
export const GearIcon = ({ size = 22, ...p }: P) => (
  <svg {...base(size)} {...p}><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09a1.65 1.65 0 00-1.08-1.51 1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09a1.65 1.65 0 001.51-1.08 1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 012.83-2.83l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 012.83 2.83l-.06.06a1.65 1.65 0 00-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z" /></svg>
);
