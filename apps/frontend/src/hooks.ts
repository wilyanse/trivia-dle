import { useEffect, useState } from "react";
import { formatCountdown, secondsToNextUtcMidnight } from "./game/data";

/** Live countdown (HH:MM:SS) to the next 00:00 UTC puzzle rollover. */
export function useCountdown(): string {
  const [secs, setSecs] = useState(() => secondsToNextUtcMidnight());
  useEffect(() => {
    const id = setInterval(() => setSecs(secondsToNextUtcMidnight()), 1000);
    return () => clearInterval(id);
  }, []);
  return formatCountdown(secs);
}
