import type { WorkoutSegment } from "../types";

export type ProfileZone = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10;

export function profileZoneForSegment(segment: WorkoutSegment): ProfileZone {
  if (segment.displayZone !== null) {
    return Math.min(10, Math.max(1, segment.displayZone)) as ProfileZone;
  }

  const midpoint = intensityMidpoint(segment);
  if (midpoint <= 55) return 2;
  if (midpoint <= 70) return 4;
  if (midpoint <= 85) return 6;
  if (midpoint <= 105) return 8;
  return 10;
}

export function intensityMidpoint(segment: WorkoutSegment): number {
  if (segment.targetIntensityPercentMin === null || segment.targetIntensityPercentMax === null) {
    return 55;
  }
  return (segment.targetIntensityPercentMin + segment.targetIntensityPercentMax) / 2;
}
