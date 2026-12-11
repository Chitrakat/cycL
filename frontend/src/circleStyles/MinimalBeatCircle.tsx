import { useEffect, useMemo, useRef } from "react";
import { themeByZoneColor } from "../lib/zone";
import type { CircleStyleProps } from "./types";

export function MinimalBeatCircle({
  zone,
  zoneColor,
  targetRpm,
  isPaused,
}: CircleStyleProps) {
  const theme = themeByZoneColor(zoneColor);
  const pulseRef = useRef<HTMLDivElement>(null);
  const ticksRef = useRef<HTMLDivElement>(null);
  const dashOffset = useMemo(() => (targetRpm % 100) / 100, [targetRpm]);

  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (isPaused || reduceMotion) {
      if (pulseRef.current) {
        pulseRef.current.style.transform = "scale(1)";
        pulseRef.current.style.boxShadow = `0 24px 70px ${theme.ring1}`;
      }
      return;
    }

    let frame = 0;
    const startedAt = performance.now();
    const rotationDuration = 60000 / Math.max(targetRpm, 1);

    const animate = (now: number) => {
      const progress = ((now - startedAt) % rotationDuration) / rotationDuration;
      const angle = progress * Math.PI * 2;
      const beat = (Math.cos(angle * 2) + 1) / 2;
      const pulse = Math.pow(beat, 3);

      if (ticksRef.current) {
        ticksRef.current.style.transform = `rotate(${angle}rad)`;
      }
      if (pulseRef.current) {
        pulseRef.current.style.transform = `scale(${1 + pulse * 0.055})`;
        pulseRef.current.style.boxShadow =
          `0 24px ${70 + pulse * 45}px ${theme.ring1}`;
      }
      frame = requestAnimationFrame(animate);
    };

    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [isPaused, targetRpm, theme.ring1]);

  return (
    <div className="live-circle">
      <div
        className="live-circle__ring live-circle__ring--outer"
        style={{ backgroundColor: theme.ring2 }}
      />
      <div
        className="live-circle__ring live-circle__ring--inner"
        style={{ backgroundColor: theme.ring1 }}
      />
      <div
        ref={pulseRef}
        className="live-circle__core num"
        style={{
          backgroundColor: theme.core,
          boxShadow: `0 24px 70px ${theme.ring1}`,
          willChange: "transform, box-shadow",
        }}
      >
        {zone}
      </div>
      <div ref={ticksRef} className="live-circle__ticks">
        <span
          className="live-circle__tick live-circle__tick--top"
          style={{ opacity: 0.95 - dashOffset * 0.25 }}
        />
        <span className="live-circle__tick live-circle__tick--bottom" />
      </div>
    </div>
  );
}
