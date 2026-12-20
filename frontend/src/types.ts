export type Difficulty = "easy" | "medium" | "hard";

export type ZoneColor = "deepGreen" | "green" | "olive" | "orange" | "purple";

export interface WorkoutPickerState {
  durationMinutes: number;
  workoutType: string;
  difficulty: Difficulty;
  fitnessLevel: "beginner" | "intermediate" | "advanced";
}

export interface WorkoutSession {
  id: number;
  templateId: number;
  templateVersion: number | null;
  generationVersion: string | null;
  workoutType: string;
  durationMinutes: number;
  fitnessLevel: "beginner" | "intermediate" | "advanced";
  powerProfile: number[];
  segments: WorkoutSegment[];
}

export interface WorkoutSegment {
  role: string;
  blockId: string | null;
  repetition: number | null;
  durationSeconds: number;
  rpe: number | null;
  trainingZone: string | null;
  displayZone: number | null;
  targetIntensityPercentMin: number | null;
  targetIntensityPercentMax: number | null;
  cadenceRpmMin: number | null;
  cadenceRpmMax: number | null;
  confidence: number | null;
  inferred: boolean | null;
}
