import { useMemo } from "react";
import { themeByZoneColor } from "../lib/zone";
import type { CircleStyleProps } from "./types";

export function DefaultCircle({
  zone,
  zoneColor,
  targetRpm,
  isPaused,
}: CircleStyleProps) {
  const theme = themeByZoneColor(zoneColor);
  const dashOffset = useMemo(() => (targetRpm % 100) / 100, [targetRpm]);
  const animationDuration = 60 / Math.max(targetRpm, 1);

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
        className="live-circle__core num"
        style={{
          backgroundColor: theme.core,
          boxShadow: `0 24px 70px ${theme.ring1}`,
        }}
      >
        {zone}
      </div>
      <div
        className="live-circle__ticks"
        style={{
          animation: `spin ${animationDuration}s linear infinite`,
          animationPlayState: isPaused ? "paused" : "running",
        }}
      >
        <span
          className="live-circle__tick live-circle__tick--top"
          style={{ opacity: 0.95 - dashOffset * 0.25 }}
        />
        <span className="live-circle__tick live-circle__tick--bottom" />
      </div>
    </div>
  );
}
