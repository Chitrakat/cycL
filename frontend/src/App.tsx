import { useCallback, useEffect, useRef, useState } from "react";
import "./App.css";
import { AboutScreen } from "./components/AboutScreen";
import { GenerateWorkoutModal } from "./components/GenerateWorkoutModal";
import { HomeScreen } from "./components/HomeScreen";
import { WorkoutScreen } from "./components/WorkoutScreen";
import {
  ApiError,
  fetchDurations,
  fetchWorkoutTypes,
  generateWorkoutFromBackend,
  recordWorkoutEvent,
} from "./lib/api";
import type { WorkoutPickerState, WorkoutSession } from "./types";

type Screen = "home" | "about" | "workout";

function App() {
  const [screen, setScreen] = useState<Screen>("home");
  const [modalOpen, setModalOpen] = useState(false);
  const [loadingGenerate, setLoadingGenerate] = useState(false);
  const [types, setTypes] = useState<string[]>([]);
  const [durations, setDurations] = useState<number[]>([]);
  const [elapsed, setElapsed] = useState(0);
  const [paused, setPaused] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);
  const [optionsError, setOptionsError] = useState<string | null>(null);
  const [eventError, setEventError] = useState<string | null>(null);
  const completedSessionRef = useRef<number | null>(null);
  const previewCacheRef = useRef<Map<string, WorkoutSession>>(new Map());

  const [picker, setPicker] = useState<WorkoutPickerState>({
    durationMinutes: 30,
    workoutType: "",
    difficulty: "medium",
    fitnessLevel: "intermediate",
  });

  const [session, setSession] = useState<WorkoutSession | null>(null);
  const [previewSession, setPreviewSession] = useState<WorkoutSession | null>(null);

  const loadTypes = useCallback(async () => {
    setOptionsError(null);
    try {
      const list = await fetchWorkoutTypes();
      if (!list.length) return;
      setTypes(list);
      setPicker((prev) => ({ ...prev, workoutType: list[0] }));
    } catch (error) {
      setTypes([]);
      setOptionsError(errorMessage(error));
    }
  }, []);

  useEffect(() => {
    void loadTypes();
  }, [loadTypes]);

  useEffect(() => {
    if (!picker.workoutType) return;
    let current = true;
    setOptionsError(null);
    setDurations([]);
    void fetchDurations(picker.workoutType)
      .then((list) => {
        if (!current) return;
        setDurations(list);
        setPicker((prev) => {
          if (list.includes(prev.durationMinutes)) return prev;
          return { ...prev, durationMinutes: list[0] ?? prev.durationMinutes };
        });
      })
      .catch((error: unknown) => {
        if (!current) return;
        setOptionsError(errorMessage(error));
      });
    return () => {
      current = false;
    };
  }, [picker.workoutType]);

  useEffect(() => {
    if (screen !== "workout" || paused || !session) return;
    if (elapsed >= session.durationMinutes * 60) return;
    const timer = window.setInterval(() => {
      setElapsed((s) => s + 1);
    }, 1000);

    return () => window.clearInterval(timer);
  }, [screen, paused, session, elapsed]);

  useEffect(() => {
    if (
      !session ||
      elapsed < session.durationMinutes * 60 ||
      completedSessionRef.current === session.id
    ) {
      return;
    }
    completedSessionRef.current = session.id;
    void persistEvent("complete", elapsed);
  }, [elapsed, session]);

  const persistEvent = useCallback(
    (
      eventType: "pause" | "resume" | "skip" | "complete" | "abandon" | "feedback",
      elapsedSeconds: number,
      details: Record<string, unknown> = {},
    ) => {
      if (!session) return;
      setEventError(null);
      void recordWorkoutEvent(session.id, eventType, elapsedSeconds, details).catch(
        (error: unknown) => setEventError(errorMessage(error)),
      );
    },
    [session],
  );

  const handleSkipZone = (secondsToSkip: number) => {
    if (!session || secondsToSkip <= 0) return;

    const totalSeconds = session.durationMinutes * 60;
    setElapsed((current) => Math.min(current + secondsToSkip, totalSeconds));
    persistEvent("skip", elapsed, { skipped_seconds: secondsToSkip });
  };

  const handleTogglePause = () => {
    persistEvent(paused ? "resume" : "pause", elapsed);
    setPaused((value) => !value);
  };

  const handleBackFromWorkout = () => {
    if (!paused && session && elapsed < session.durationMinutes * 60) {
      persistEvent("pause", elapsed);
      setPaused(true);
    }
    setPreviewSession(null);
    setScreen("home");
  };

  const handleStopWorkout = () => {
    if (session && elapsed < session.durationMinutes * 60) {
      persistEvent("abandon", elapsed);
    }
    setSession(null);
    setElapsed(0);
    setPaused(false);
    setEventError(null);
    setPreviewSession(null);
    setGenerationError(null);
    completedSessionRef.current = null;
    setScreen("home");
  };

  const handleGenerate = async () => {
    setGenerationError(null);
    const cacheKey = workoutPickerKey(picker);
    const cached = previewCacheRef.current.get(cacheKey);
    if (cached) {
      setPreviewSession(cached);
      setLoadingGenerate(false);
      return;
    }
    try {
      setLoadingGenerate(true);
      const generated = await generateWorkoutFromBackend(
        picker.workoutType,
        picker.durationMinutes,
        picker.difficulty,
        picker.fitnessLevel,
      );
      setPreviewSession(generated);
      previewCacheRef.current.set(cacheKey, generated);
    } catch (error) {
      setGenerationError(errorMessage(error));
    } finally {
      setLoadingGenerate(false);
    }
  };

  const handlePickerChange = (next: WorkoutPickerState) => {
    setPicker(next);
    setPreviewSession(null);
    setGenerationError(null);
  };

  const retryOptions = async () => {
    if (!picker.workoutType) {
      await loadTypes();
      return;
    }

    setOptionsError(null);
    try {
      const list = await fetchDurations(picker.workoutType);
      setDurations(list);
      setPicker((prev) => ({
        ...prev,
        durationMinutes: list.includes(prev.durationMinutes)
          ? prev.durationMinutes
          : list[0],
      }));
    } catch (error) {
      setOptionsError(errorMessage(error));
    }
  };

  const handleStartPreview = () => {
    if (!previewSession) return;
    setSession(previewSession);
    completedSessionRef.current = null;
    setElapsed(0);
    setPaused(false);
    setScreen("workout");
    setModalOpen(false);
  };

  const handleOpenGenerator = () => {
    setPreviewSession(null);
    setGenerationError(null);
    setModalOpen(true);
  };

  const handleCloseGenerator = () => {
    setPreviewSession(null);
    setGenerationError(null);
    setModalOpen(false);
  };

  const handleBackToOptions = () => {
    setPreviewSession(null);
    setGenerationError(null);
  };

  return (
    <div className={screen === "workout" ? "min-h-[100dvh] w-full bg-black" : "min-h-screen bg-black"}>
      {screen === "home" ? (
        <HomeScreen
          hasActiveWorkout={session !== null}
          onOpenGenerate={handleOpenGenerator}
          onStartLive={() => {
            if (session) setScreen("workout");
          }}
          onOpenAbout={() => setScreen("about")}
        />
      ) : screen === "about" ? (
        <AboutScreen onClose={() => setScreen("home")} />
      ) : (
        <main className="min-h-[100dvh] w-full bg-black">
          <WorkoutScreen
            session={session}
            elapsedSeconds={elapsed}
            paused={paused}
            onSkipZone={handleSkipZone}
            onTogglePause={handleTogglePause}
            onBack={handleBackFromWorkout}
            onStop={handleStopWorkout}
            eventError={eventError}
            onFeedback={(rating) => persistEvent("feedback", elapsed, { difficulty_rating: rating })}
          />
        </main>
      )}

      <GenerateWorkoutModal
        open={modalOpen}
        loading={loadingGenerate}
        state={picker}
        durations={durations}
        types={types}
        error={generationError}
        optionsError={optionsError}
        generatedSession={previewSession}
        onClose={handleCloseGenerator}
        onBackToOptions={handleBackToOptions}
        onStateChange={handlePickerChange}
        onGenerate={handleGenerate}
        onStart={handleStartPreview}
        onRetryOptions={retryOptions}
      />
    </div>
  );
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiError || error instanceof Error) return error.message;
  return "Something went wrong. Please retry.";
}

function workoutPickerKey(picker: WorkoutPickerState): string {
  return [
    picker.workoutType,
    picker.durationMinutes,
    picker.difficulty,
    picker.fitnessLevel,
  ].join("|");
}

export default App;
