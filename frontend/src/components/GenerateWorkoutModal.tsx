import { ChevronLeft, ChevronRight } from "lucide-react";
import type { Difficulty, WorkoutPickerState, WorkoutSession } from "../types";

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

const difficulties: { key: Difficulty; label: string; color: string }[] = [
  { key: "easy", label: "Easy", color: "#62B30F" },
  { key: "medium", label: "Medium", color: "#FFD21F" },
  { key: "hard", label: "Hard", color: "#FF3B43" },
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
  if (!open) return null;

  const durationIndex = Math.max(durations.indexOf(state.durationMinutes), 0);
  const typeIndex = Math.max(types.indexOf(state.workoutType), 0);

  const shiftDuration = (delta: -1 | 1) => {
    if (!durations.length) return;
    const next = (durationIndex + delta + durations.length) % durations.length;
    onStateChange({ ...state, durationMinutes: durations[next] });
  };

  const shiftType = (delta: -1 | 1) => {
    if (!types.length) return;
    const next = (typeIndex + delta + types.length) % types.length;
    onStateChange({ ...state, workoutType: types[next] });
  };

  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-black/55 p-4 sm:items-center">
      <div className="max-h-[90vh] w-full max-w-md overflow-y-auto rounded-2xl border border-white/10 bg-cy-card p-4 shadow-2xl">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-lg font-bold text-cy-text">Generate Workout</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md border border-white/20 px-2 py-1 text-sm text-cy-muted"
          >
            Close
          </button>
        </div>

        <div className="space-y-3 rounded-xl bg-cy-surface p-3">
          {optionsError ? (
            <div role="alert" className="rounded-xl border border-red-400/30 bg-red-500/10 p-3 text-sm text-red-100">
              <p>{optionsError}</p>
              <button type="button" onClick={onRetryOptions} className="mt-2 font-bold text-cy-orange">
                Retry loading options
              </button>
            </div>
          ) : null}

          <div className="flex items-center justify-between rounded-full bg-[#1f2125] px-2 py-2">
            <button
              type="button"
              onClick={() => shiftDuration(-1)}
              className="rounded-full bg-cy-orange p-2 text-black"
              disabled={!durations.length}
              aria-label="Previous duration"
            >
              <ChevronLeft className="h-5 w-5" />
            </button>
            <span className="text-xl font-medium tracking-wide">{state.durationMinutes} mins</span>
            <button
              type="button"
              onClick={() => shiftDuration(1)}
              className="rounded-full bg-cy-orange p-2 text-black"
              disabled={!durations.length}
              aria-label="Next duration"
            >
              <ChevronRight className="h-5 w-5" />
            </button>
          </div>

          <div className="flex items-center justify-between rounded-full bg-[#1f2125] px-2 py-2">
            <button
              type="button"
              onClick={() => shiftType(-1)}
              className="rounded-full bg-cy-orange p-2 text-black"
              disabled={!types.length}
              aria-label="Previous workout type"
            >
              <ChevronLeft className="h-5 w-5" />
            </button>
            <span className="text-2xl font-medium">{state.workoutType || "Unavailable"}</span>
            <button
              type="button"
              onClick={() => shiftType(1)}
              className="rounded-full bg-cy-orange p-2 text-black"
              disabled={!types.length}
              aria-label="Next workout type"
            >
              <ChevronRight className="h-5 w-5" />
            </button>
          </div>

          <label className="block rounded-xl bg-[#26282d] p-3 text-sm text-cy-muted">
            <span className="flex items-center justify-between">
              <span>Rider FTP</span>
              <span className="text-xs">Used for every difficulty</span>
            </span>
            <span className="mt-2 flex items-center gap-2">
              <input
                type="number"
                min={50}
                max={500}
                step={1}
                value={state.ftp}
                onChange={(event) => {
                  const ftp = Number(event.target.value);
                  if (Number.isFinite(ftp)) onStateChange({ ...state, ftp });
                }}
                className="w-full rounded-lg border border-white/15 bg-black/30 px-3 py-2 text-lg text-cy-text outline-none focus:border-cy-orange"
                aria-label="Rider FTP in watts"
              />
              <span className="text-lg font-bold text-cy-text">W</span>
            </span>
          </label>

          <label className="block rounded-xl bg-[#26282d] p-3 text-sm text-cy-muted">
            Fitness profile
            <select
              value={state.fitnessLevel}
              onChange={(event) =>
                onStateChange({
                  ...state,
                  fitnessLevel: event.target.value as WorkoutPickerState["fitnessLevel"],
                })
              }
              className="mt-2 w-full rounded-lg border border-white/15 bg-black/30 px-3 py-2 text-cy-text"
            >
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </label>

          <div className="mt-4 flex overflow-hidden rounded-2xl bg-[#26282d] p-2">
            {difficulties.map((d) => {
              const selected = d.key === state.difficulty;
              return (
                <button
                  key={d.key}
                  type="button"
                  onClick={() => onStateChange({ ...state, difficulty: d.key })}
                  className={`flex-1 rounded-full px-3 py-8 text-lg transition ${selected ? "shadow-2xl" : "bg-[#3a3d44] text-cy-muted opacity-90"}`}
                  style={selected ? { backgroundColor: d.color, color: "#101010" } : undefined}
                >
                  {d.label}
                </button>
              );
            })}
          </div>

          {error ? (
            <div role="alert" className="rounded-xl border border-red-400/30 bg-red-500/10 p-3 text-sm text-red-100">
              {error}
            </div>
          ) : null}

          {generatedSession ? (
            <WorkoutOverview session={generatedSession} />
          ) : null}

          <button
            type="button"
            onClick={generatedSession ? onStart : onGenerate}
            disabled={
              loading ||
              !generatedSession &&
                (!state.workoutType ||
                  !durations.length ||
                  state.ftp < 50 ||
                  state.ftp > 500)
            }
            className="mt-2 w-full rounded-full bg-cy-orange px-4 py-3 text-lg font-bold text-black transition hover:brightness-110 disabled:opacity-50"
          >
            {loading
              ? "Generating..."
              : generatedSession
                ? "Start Workout"
                : error
                  ? "Retry Generation"
                  : "Generate Workout"}
          </button>
        </div>
      </div>
    </div>
  );
}

function WorkoutOverview({ session }: { session: WorkoutSession }) {
  return (
    <section className="rounded-xl border border-cy-orange/25 bg-black/30 p-3" aria-label="Workout overview">
      <p className="text-xs uppercase tracking-[0.2em] text-cy-orange">Workout overview</p>
      <div className="mt-2 flex items-end justify-between gap-3">
        <div>
          <h4 className="text-xl font-bold text-cy-text">{session.workoutType}</h4>
          <p className="text-sm text-cy-muted">{session.durationMinutes} min at {session.ftp} W FTP</p>
        </div>
        <span className="text-sm text-cy-muted">{session.segments.length} phases</span>
      </div>
      <ol className="mt-3 max-h-52 space-y-2 overflow-y-auto">
        {session.segments.map((segment, index) => (
          <li key={`${segment.blockId ?? "segment"}-${index}`} className="rounded-lg bg-white/5 p-2 text-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="font-bold capitalize text-cy-text">{formatPhase(segment.role)}</span>
              <span className="text-cy-muted">{formatClock(segment.durationSeconds)}</span>
            </div>
            <p className="mt-1 text-cy-muted">
              {formatWatts(segment.targetWattsMin, segment.targetWattsMax)}
              {" · "}
              {formatCadence(segment.cadenceRpmMin, segment.cadenceRpmMax)}
            </p>
            <p className="mt-1 text-xs text-cy-muted">
              {segment.confidence === null
                ? "Confidence unavailable"
                : `${segment.inferred ? "Inferred · " : ""}${Math.round(segment.confidence * 100)}% confidence`}
            </p>
          </li>
        ))}
      </ol>
    </section>
  );
}

function formatPhase(role: string) {
  return role.replaceAll("_", " ");
}

function formatClock(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

function formatWatts(min: number | null, max: number | null) {
  if (min === null || max === null) return "Watts unavailable";
  return min === max ? `${min} W` : `${min}–${max} W`;
}

function formatCadence(min: number | null, max: number | null) {
  if (min === null || max === null) return "Cadence unavailable";
  return min === max ? `${min} rpm` : `${min}–${max} rpm`;
}
