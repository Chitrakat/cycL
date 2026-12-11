import { useEffect } from "react";
import { ArrowLeft } from "lucide-react";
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
  onBackToOptions: () => void;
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

type Tone = "green" | "orange" | "red" | "purple";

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
  onBackToOptions,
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
  const previewOpen = generatedSession !== null;

  return (
    <div
      className={`fixed inset-0 z-50 flex items-end justify-center bg-black/75 sm:items-center ${
        previewOpen ? "p-0" : "sm:p-6"
      }`}
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="generator-title"
        className={`flex h-[100dvh] w-full flex-col overflow-hidden bg-black pb-[env(safe-area-inset-bottom)] ${
          previewOpen
            ? "max-w-none"
            : "max-w-[560px] sm:h-[min(860px,calc(100dvh-3rem))] sm:rounded-2xl sm:border sm:border-white/10"
        }`}
      >
        <header className="flex shrink-0 items-center gap-3 border-b border-white/10 px-5 py-3">
          {previewOpen ? (
            <button
              type="button"
              onClick={onBackToOptions}
              className="grid h-11 w-11 shrink-0 place-items-center rounded-full border border-white/12 text-white transition-colors hover:bg-white/10"
              aria-label="Back to workout options"
            >
              <ArrowLeft className="h-5 w-5" aria-hidden="true" />
            </button>
          ) : null}
          <h2 id="generator-title" className="font-sans text-lg font-semibold text-white">
            {previewOpen
              ? `Ready to Ride | ${generatedSession.workoutType}`
              : "Generate Workout"}
          </h2>
          {!previewOpen ? (
            <button
              type="button"
              onClick={onClose}
              className="ml-auto font-sans text-sm font-medium text-cy-muted transition-colors hover:text-white"
            >
              Close
            </button>
          ) : null}
        </header>

        <div className={`min-h-0 flex-1 overflow-y-auto px-5 py-6 ${previewOpen ? "flex items-center" : ""}`}>
          <div className={`${previewOpen ? "mx-auto w-full max-w-[1200px]" : "space-y-7"}`}>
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

            {!previewOpen ? <ButtonGroup
              label="Duration"
              value={state.durationMinutes}
              options={durations.map((duration) => ({
                value: duration,
                label: <><Num>{duration}</Num> min</>,
              }))}
              selectedTone={durationTone}
              onChange={(durationMinutes) => onStateChange({ ...state, durationMinutes })}
            /> : null}

            {!previewOpen ? <ButtonGroup
              label="Workout type"
              value={state.workoutType}
              options={types.map((type) => ({ value: type, label: type }))}
              selectedTone={workoutTypeTone}
              onChange={(workoutType) => onStateChange({ ...state, workoutType })}
            /> : null}

            {!previewOpen ? <ButtonGroup
              label="Rider level"
              value={state.fitnessLevel}
              options={riderLevels.map(({ key, label }) => ({ value: key, label }))}
              selectedTone={riderTone}
              onChange={(fitnessLevel) => onStateChange({ ...state, fitnessLevel })}
            /> : null}

            {!previewOpen ? <ButtonGroup
              label="Intensity"
              value={state.difficulty}
              options={difficulties.map(({ key, label }) => ({ value: key, label }))}
              selectedTone={difficultyTone}
              onChange={(difficulty) => onStateChange({ ...state, difficulty })}
            /> : null}

            {error ? (
              <div role="alert" className="rounded-xl border border-white/15 bg-cy-surface p-4 font-body text-sm leading-5 text-white">
                {error}
              </div>
            ) : null}

            {generatedSession ? (
              <div className="generator-preview">
                <div className="generator-preview__intro">
                  <p>Ready to ride</p>
                  <span>
                    <Num>{generatedSession.durationMinutes}</Num> min ·{" "}
                    <Num>{generatedSession.segments.length}</Num> phases
                  </span>
                </div>
                <WorkoutProfile phases={generatedSession.segments} equalWidths />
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
            className={`h-[52px] w-full rounded-full px-5 font-sans text-sm font-bold text-black transition-colors hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50 ${
              generatedSession ? "bg-cy-green" : "bg-cy-orange"
            }`}
          >
            {loading ? "Preparing workout..." : generatedSession ? "Start Workout" : "Generate Workout"}
          </button>
        </footer>
      </section>
    </div>
  );
}

function durationTone(duration: number): Tone {
  if (duration >= 60) return "purple";
  if (duration >= 40) return "red";
  if (duration >= 30) return "orange";
  return "green";
}

function workoutTypeTone(type: string): Tone {
  const normalized = type.toLowerCase();
  if (normalized.includes("hiit") || normalized.includes("vo2")) return "red";
  if (normalized.includes("power") || normalized.includes("sweet")) return "orange";
  return "green";
}

function riderTone(level: WorkoutPickerState["fitnessLevel"]): Tone {
  if (level === "advanced") return "red";
  if (level === "intermediate") return "orange";
  return "green";
}

function difficultyTone(difficulty: Difficulty): Tone {
  if (difficulty === "hard") return "purple";
  if (difficulty === "medium") return "orange";
  return "green";
}
