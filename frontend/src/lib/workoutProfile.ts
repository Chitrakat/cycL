import type { WorkoutSegment } from "../types";

export type ProfileZone = 1 | 2 | 3 | 4 | 5;

export function profileZoneForSegment(segment: WorkoutSegment): ProfileZone {
  if (segment.displayZone !== null) {
    return Math.min(5, Math.max(1, Math.ceil(segment.displayZone / 2))) as ProfileZone;
  }

  const midpoint = intensityMidpoint(segment);
  if (midpoint <= 60) return 1;
  if (midpoint <= 75) return 2;
  if (midpoint <= 90) return 3;
  if (midpoint <= 105) return 4;
  return 5;
}

export function intensityMidpoint(segment: WorkoutSegment): number {
  if (segment.targetIntensityPercentMin === null || segment.targetIntensityPercentMax === null) {
    return 55;
  }
  return (segment.targetIntensityPercentMin + segment.targetIntensityPercentMax) / 2;
}
