import { useEffect, useRef } from "react";
import { themeByZoneColor } from "../lib/zone";
import type { CircleStyleProps } from "./types";

export function BeatCircle({
  zone,
  zoneColor,
  targetRpm,
  isPaused,
}: CircleStyleProps) {
  const theme = themeByZoneColor(zoneColor);
  const pulseRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (isPaused || reduceMotion) {
      if (pulseRef.current) {
        pulseRef.current.style.transform = "scale(1)";
        pulseRef.current.style.boxShadow = `0 0 44px ${theme.ring1}`;
      }
      return;
    }
    let frame = 0;
    const startedAt = performance.now();
    const beatDuration = 30000 / Math.max(targetRpm, 1);

    const animate = (now: number) => {
      const angle = ((now - startedAt) % beatDuration) / beatDuration * Math.PI * 2;
      const wave = (Math.cos(angle) + 1) / 2;
      const scale = 0.94 + wave * 0.06;
      const glowSize = 24 + wave * 56;
      if (pulseRef.current) {
        pulseRef.current.style.transform = `scale(${scale})`;
        pulseRef.current.style.boxShadow =
          `0 0 ${glowSize * 0.55}px ${theme.ring1}, ` +
          `0 0 ${glowSize}px ${theme.ring2}`;
      }
      frame = requestAnimationFrame(animate);
    };

    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [isPaused, targetRpm, theme.ring1, theme.ring2]);

  return (
    <div className="live-circle live-circle--home">
      <div
        ref={pulseRef}
        className="live-circle-home__pulse"
        style={{ borderColor: theme.core }}
      >
        <div className="live-circle-home__core num">
          {zone}
        </div>
      </div>
    </div>
  );
}
