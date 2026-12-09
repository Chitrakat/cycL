import { useMemo, useState } from "react";
import { intensityMidpoint, profileZoneForSegment } from "../lib/workoutProfile";
import type { WorkoutSegment } from "../types";
import { Num } from "./Num";

interface WorkoutProfileProps {
  phases: WorkoutSegment[];
  currentIndex?: number;
}

export function WorkoutProfile({ phases, currentIndex }: WorkoutProfileProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const summary = useMemo(() => {
    const totalSeconds = phases.reduce((sum, phase) => sum + phase.durationSeconds, 0);
    const weightedIntensity = totalSeconds
      ? phases.reduce(
          (sum, phase) => sum + intensityMidpoint(phase) * phase.durationSeconds,
          0,
        ) / totalSeconds
      : 0;
    return { totalSeconds, averageIntensity: Math.round(weightedIntensity) };
  }, [phases]);

  if (!phases.length) return null;

  const selected = phases[Math.min(activeIndex, phases.length - 1)];

  return (
    <section aria-label="Workout profile" className="font-sans">
      <p className="mb-3 text-xs font-medium text-cy-muted">
        <Num>{formatMinutes(summary.totalSeconds)}</Num> min
        <span aria-hidden="true"> · </span>
        <Num>{phases.length}</Num> phases
        <span aria-hidden="true"> · </span>
        <Num>{summary.averageIntensity}</Num>% FTP average
      </p>

      <div className="flex h-[140px] w-full items-end overflow-hidden rounded-sm bg-cy-surface px-1 pt-2">
        {phases.map((phase, index) => {
          const zone = profileZoneForSegment(phase);
          const height = Math.max(14, Math.min(100, (intensityMidpoint(phase) / 130) * 100));
          const isCurrent = currentIndex === index;
          const isActive = activeIndex === index;
          return (
            <button
              key={`${phase.blockId ?? phase.role}-${index}`}
              type="button"
              className="group flex h-full min-w-0 flex-1 items-end px-px focus-visible:z-10"
              style={{ flexGrow: phase.durationSeconds }}
              onClick={() => setActiveIndex(index)}
              onMouseEnter={() => setActiveIndex(index)}
              onFocus={() => setActiveIndex(index)}
              aria-label={`${formatPhase(phase.role)}, ${formatDuration(phase.durationSeconds)}`}
            >
              <span
                className={`block w-full transition-opacity ${isActive || isCurrent ? "opacity-100" : "opacity-70"} group-hover:opacity-100`}
                style={{
                  height: `${height}%`,
                  backgroundColor: `var(--zone-${zone})`,
                  boxShadow: isCurrent ? "inset 0 0 0 2px #fff" : undefined,
                }}
              />
            </button>
          );
        })}
      </div>

      <p className="mt-3 min-h-10 font-body text-sm leading-5 text-cy-text">
        <span className="font-bold capitalize">{formatPhase(selected.role)}</span>
        <span aria-hidden="true"> · </span>
        <Num>{formatDuration(selected.durationSeconds)}</Num>
        <span aria-hidden="true"> · </span>
        {formatIntensity(selected)}
        <span aria-hidden="true"> · </span>
        {formatCadence(selected)}
      </p>
    </section>
  );
}

function formatPhase(role: string) {
  return role.replaceAll("_", " ");
}

function formatMinutes(seconds: number) {
  return Math.round(seconds / 60);
}

function formatDuration(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

function formatIntensity(phase: WorkoutSegment) {
  const { targetIntensityPercentMin: min, targetIntensityPercentMax: max } = phase;
  if (min === null || max === null) return "FTP unavailable";
  return min === max ? <><Num>{min}</Num>% FTP</> : <><Num>{min}–{max}</Num>% FTP</>;
}

function formatCadence(phase: WorkoutSegment) {
  const { cadenceRpmMin: min, cadenceRpmMax: max } = phase;
  if (min === null || max === null) return "cadence unavailable";
  const target = Math.round((min + max) / 2);
  return <><Num>{target}</Num> rpm</>;
}
