import type { ZoneColor } from "../types";

export interface CircleStyleProps {
  zone: number;
  zoneColor: ZoneColor;
  targetRpm: number;
  phaseProgress: number;
  isPaused: boolean;
}
