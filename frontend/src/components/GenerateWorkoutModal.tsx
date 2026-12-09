import { useEffect } from "react";
import type { Difficulty, WorkoutPickerState, WorkoutSession } from "../types";
import { ButtonGroup } from "./ButtonGroup";
import { Num } from "./Num";
import { WorkoutProfile } from "./WorkoutProfile";

interface GenerateWorkoutModalProps {
  open: boolean;
  loading: boolean;
  state: WorkoutPickerState;
  durations: number[];
  types: string[];
  error: string | null;
  optionsError: string | null;
  generatedSession: WorkoutSession | null;
  onClose: () => void;
  onStateChange: (next: WorkoutPickerState) => void;
  onGenerate: () => void;
  onStart: () => void;
  onRetryOptions: () => void;
}

const difficulties: { key: Difficulty; label: string }[] = [
  { key: "easy", label: "Easy" },
  { key: "medium", label: "Medium" },
  { key: "hard", label: "Hard" },
];

const riderLevels: { key: WorkoutPickerState["fitnessLevel"]; label: string }[] = [
  { key: "beginner", label: "Beginner" },
  { key: "intermediate", label: "Intermediate" },
  { key: "advanced", label: "Advanced" },
];

export function GenerateWorkoutModal({
  open,
  loading,
  state,
  durations,
  types,
  error,
  optionsError,
  generatedSession,
  onClose,
  onStateChange,
  onGenerate,
  onStart,
  onRetryOptions,
}: GenerateWorkoutModalProps) {
  useEffect(() => {
    if (!open) return;
    const previousOverflow = document.body.style.overflow;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", closeOnEscape);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [onClose, open]);

  if (!open) return null;

  const unavailable = !state.workoutType || !durations.length;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/75 sm:items-center sm:p-6"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="generator-title"
        className="flex h-[100dvh] w-full max-w-[560px] flex-col overflow-hidden bg-black pb-[env(safe-area-inset-bottom)] sm:h-[min(860px,calc(100dvh-3rem))] sm:rounded-2xl sm:border sm:border-white/10"
      >
        <header className="flex shrink-0 items-center justify-between border-b border-white/10 px-5 py-4">
          <h2 id="generator-title" className="font-sans text-lg font-semibold text-white">
            Generate Workout
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="font-sans text-sm font-medium text-cy-muted transition-colors hover:text-white"
          >
            Close
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-6">
          <div className="space-y-7">
            {optionsError ? (
              <div role="alert" className="rounded-xl border border-white/15 bg-cy-surface p-4">
                <p className="font-body text-sm leading-5 text-white">{optionsError}</p>
                <button
                  type="button"
                  onClick={onRetryOptions}
                  className="mt-2 font-sans text-sm font-semibold text-white underline underline-offset-4"
                >
                  Retry loading options
                </button>
              </div>
            ) : null}

            <ButtonGroup
              label="Duration"
              value={state.durationMinutes}
              options={durations.map((duration) => ({
                value: duration,
                label: <><Num>{duration}</Num> min</>,
              }))}
              onChange={(durationMinutes) => onStateChange({ ...state, durationMinutes })}
            />

            <ButtonGroup
              label="Workout type"
              value={state.workoutType}
              options={types.map((type) => ({ value: type, label: type }))}
              onChange={(workoutType) => onStateChange({ ...state, workoutType })}
            />

            <ButtonGroup
              label="Rider level"
              value={state.fitnessLevel}
              options={riderLevels.map(({ key, label }) => ({ value: key, label }))}
              onChange={(fitnessLevel) => onStateChange({ ...state, fitnessLevel })}
            />

            <ButtonGroup
              label="Intensity"
              value={state.difficulty}
              options={difficulties.map(({ key, label }) => ({ value: key, label }))}
              onChange={(difficulty) => onStateChange({ ...state, difficulty })}
            />

            {error ? (
              <div role="alert" className="rounded-xl border border-white/15 bg-cy-surface p-4 font-body text-sm leading-5 text-white">
                {error}
              </div>
            ) : null}

            {generatedSession ? (
              <div className="border-t border-white/10 pt-6">
                <WorkoutProfile phases={generatedSession.segments} />
              </div>
            ) : (
              <p className="font-body text-sm leading-5 text-cy-muted">
                Choose your ride settings, then prepare the workout to preview its profile.
              </p>
            )}
          </div>
        </div>

        <footer className="shrink-0 border-t border-white/10 bg-black p-4">
          <button
            type="button"
            onClick={generatedSession ? onStart : onGenerate}
            disabled={loading || unavailable}
            className="h-[52px] w-full rounded-full bg-cy-green px-5 font-sans text-sm font-bold text-black transition-colors hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Preparing workout..." : "Start Workout"}
          </button>
        </footer>
      </section>
    </div>
  );
}
