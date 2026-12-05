import type { WorkoutSegment, WorkoutSession } from "../types";

const configuredApiBase = import.meta.env.VITE_API_BASE_URL?.trim();
const rawApiBase = (configuredApiBase || "http://localhost:8000/api/v1").replace(/\/+$/, "");
const API_BASE = rawApiBase.endsWith("/workouts") ? rawApiBase : `${rawApiBase}/workouts`;

interface TypesResponse {
  types: string[];
}

interface DurationsResponse {
  durations: number[];
}

interface TemplatesResponse {
  templates: TemplateOption[];
}

interface TemplateOption {
  id: number;
  workout_type: string;
  duration_minutes: number;
  name: string;
}

interface GeneratePayload {
  template_id: number;
  duration_minutes: number;
  ftp: number;
  fitness_level: "beginner" | "intermediate" | "advanced";
  scaling_type: "easy" | "medium" | "hard";
}

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type UnknownRecord = Record<string, unknown>;

export async function fetchWorkoutTypes(): Promise<string[]> {
  const res = await fetchJson<TypesResponse>(`${API_BASE}/types`, "load workout types");
  if (!Array.isArray(res.types) || res.types.some((value) => typeof value !== "string")) {
    throw new ApiError("The workout type response was malformed. Please retry.");
  }
  if (res.types.length === 0) {
    throw new ApiError("No workout types are available from the service. Please retry later.");
  }
  return res.types;
}

export async function fetchDurations(workoutType: string): Promise<number[]> {
  const q = encodeURIComponent(workoutType);
  const res = await fetchJson<DurationsResponse>(
    `${API_BASE}/durations?workout_type=${q}`,
    "load available durations",
  );
  if (
    !Array.isArray(res.durations) ||
    res.durations.some((value) => !Number.isInteger(value) || value <= 0)
  ) {
    throw new ApiError("The duration response was malformed. Please retry.");
  }
  if (res.durations.length === 0) {
    throw new ApiError(`No durations are available for ${workoutType}. Choose another workout type.`);
  }
  return res.durations;
}

export async function generateWorkoutFromBackend(
  workoutType: string,
  durationMinutes: number,
  difficulty: "easy" | "medium" | "hard",
  ftp: number,
  fitnessLevel: "beginner" | "intermediate" | "advanced",
): Promise<WorkoutSession> {
  const templateId = await findTemplateId(workoutType, durationMinutes);
  const payload: GeneratePayload = {
    template_id: templateId,
    duration_minutes: durationMinutes,
    ftp,
    fitness_level: fitnessLevel,
    scaling_type: difficulty,
  };

  const json = await fetchJson<UnknownRecord>(`${API_BASE}/generate`, "generate workout", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!isRecord(json)) {
    throw new ApiError("The generated workout response was malformed. Please retry.");
  }
  const id = positiveNumber(json.id, "workout id");
  const responseType = nonEmptyString(json.workout_type, "workout type");
  const responseDuration = positiveInteger(json.duration_minutes, "workout duration");
  const responseFtp = positiveNumber(json.ftp, "workout FTP");
  const responseFitness = json.fitness_level;
  if (
    responseFitness !== "beginner" &&
    responseFitness !== "intermediate" &&
    responseFitness !== "advanced"
  ) {
    throw new ApiError("The generated workout has an invalid fitness profile. Please retry.");
  }

  const segments = normalizeSegments(json.segments, responseFtp);
  const powerProfile = normalizePowerProfile(json.power_profile);
  const metadata = isRecord(json.workout_metadata) ? json.workout_metadata : {};

  return {
    id,
    templateId: positiveNumber(json.template_id, "template id"),
    templateVersion: optionalPositiveInteger(json.template_version ?? metadata.template_version),
    generationVersion: optionalString(json.generation_version ?? metadata.generation_version),
    workoutType: responseType,
    durationMinutes: responseDuration,
    ftp: responseFtp,
    fitnessLevel: responseFitness,
    powerProfile,
    segments,
  };
}

export async function recordWorkoutEvent(
  workoutId: number,
  eventType: "pause" | "resume" | "skip" | "complete" | "abandon" | "feedback",
  elapsedSeconds: number,
  details: Record<string, unknown> = {},
): Promise<void> {
  await fetchJson<UnknownRecord>(`${API_BASE}/${workoutId}/events`, "record workout event", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      event_type: eventType,
      elapsed_seconds: elapsedSeconds,
      details,
    }),
  });
}

export function normalizeSegments(input: unknown, ftp: number): WorkoutSegment[] {
  if (!Array.isArray(input) || input.length === 0) {
    throw new ApiError("The generated workout has no segments. Please retry.");
  }

  return input.map((raw, index) => {
    const label = `segment ${index + 1}`;
    if (!isRecord(raw)) {
      throw new ApiError(`The generated workout has a malformed ${label}. Please retry.`);
    }

    const durationValue = raw.duration_seconds ?? raw.duration;
    const durationSeconds = positiveInteger(durationValue, `${label} duration`);

    const roleValue = raw.role ?? raw.zone ?? raw.description;
    const role = nonEmptyString(roleValue, `${label} phase`).replace(/\s+/g, "_").toLowerCase();
    const ftpRange = readRange(raw, "target_ftp_percent_min", "target_ftp_percent_max", null);
    const wattsRange = readRange(raw, "target_watts_min", "target_watts_max", null);
    const cadenceRange = readRange(
      raw,
      "cadence_rpm_min",
      "cadence_rpm_max",
      ["cadence_rpm", "cadence"],
      { allowLegacyZeroAsUnknown: true },
    );

    const targetFtpPercentMin = ftpRange?.min ?? null;
    const targetFtpPercentMax = ftpRange?.max ?? null;
    const targetWattsMin =
      wattsRange?.min ??
      (targetFtpPercentMin === null ? null : Math.round((ftp * targetFtpPercentMin) / 100));
    const targetWattsMax =
      wattsRange?.max ??
      (targetFtpPercentMax === null ? null : Math.round((ftp * targetFtpPercentMax) / 100));

    if (targetFtpPercentMin !== null && targetWattsMin !== null) {
      ensureRangeOrder(targetFtpPercentMin, targetFtpPercentMax, `${label} FTP target`);
    }
    if (targetWattsMin !== null && targetWattsMax !== null) {
      ensureRangeOrder(targetWattsMin, targetWattsMax, `${label} watt target`);
    }

    const repetition = optionalPositiveInteger(raw.repetition);
    if (raw.repetition !== undefined && raw.repetition !== null && repetition === null) {
      throw new ApiError(`The generated workout has an invalid ${label} repetition. Please retry.`);
    }

    const source = isRecord(raw.source) ? raw.source : {};
    const confidenceValue = raw.confidence ?? source.confidence;
    const confidence = optionalNumber(confidenceValue);
    if (confidence !== null && (confidence < 0 || confidence > 1)) {
      throw new ApiError(`The generated workout has an invalid ${label} confidence. Please retry.`);
    }

    const inferredValue = raw.inferred ?? source.inferred;
    if (
      inferredValue !== undefined &&
      inferredValue !== null &&
      typeof inferredValue !== "boolean"
    ) {
      throw new ApiError(`The generated workout has invalid ${label} source metadata. Please retry.`);
    }
    const rpe = optionalNumber(raw.rpe);
    if (rpe !== null && (rpe < 0 || rpe > 10)) {
      throw new ApiError(`The generated workout has an invalid ${label} RPE. Please retry.`);
    }

    return {
      role,
      blockId: optionalNonEmptyString(raw.block_id),
      repetition,
      durationSeconds,
      rpe,
      trainingZone: optionalNonEmptyString(raw.training_zone),
      displayZone: parseDisplayZone(raw.intensity_level ?? raw.power_level ?? raw.rpe),
      targetFtpPercentMin,
      targetFtpPercentMax,
      targetWattsMin,
      targetWattsMax,
      cadenceRpmMin: cadenceRange?.min ?? null,
      cadenceRpmMax: cadenceRange?.max ?? null,
      confidence,
      inferred: typeof inferredValue === "boolean" ? inferredValue : null,
    };
  });
}

function parseDisplayZone(value: unknown): number | null {
  if (value === undefined || value === null || value === "") return null;

  if (typeof value === "number") {
    return integerFromRange(value, 1, 10);
  }

  if (typeof value === "string") {
    const text = value.trim();
    const match = /^(\d+(?:\.\d+)?)\s*\/\s*(\d+(?:\.\d+)?)$/.exec(text);
    if (match) {
      const denominator = Number(match[2]);
      if (denominator <= 0) {
        throw new ApiError("A generated segment has an invalid display intensity. Please retry.");
      }
      return integerFromRange((Number(match[1]) / denominator) * 10, 1, 10);
    }

    const parsed = Number(text);
    if (!Number.isFinite(parsed)) {
      throw new ApiError("A generated segment has an invalid display intensity. Please retry.");
    }
    return integerFromRange(parsed, 1, 10);
  }

  throw new ApiError("A generated segment has an invalid display intensity. Please retry.");
}

async function findTemplateId(workoutType: string, durationMinutes: number): Promise<number> {
  const qType = encodeURIComponent(workoutType);
  const json = await fetchJson<TemplatesResponse>(
    `${API_BASE}/templates?workout_type=${qType}&duration_minutes=${durationMinutes}&limit=10`,
    "find a matching workout template",
  );
  if (!Array.isArray(json.templates)) {
    throw new ApiError("The workout template response was malformed. Please retry.");
  }

  const exact = json.templates.find(
    (item) =>
      isRecord(item) &&
      item.workout_type === workoutType &&
      item.duration_minutes === durationMinutes,
  );
  if (exact) return positiveNumber(exact.id, "template id");

  throw new ApiError(`No exact template is available for ${workoutType} at ${durationMinutes} minutes. Choose another type or duration.`);
}

async function fetchJson<T>(
  url: string,
  action: string,
  init?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new ApiError(`Could not connect to the workout service to ${action}. Check your connection and retry.`);
  }

  if (!response.ok) {
    const detail = await readErrorDetail(response);
    throw new ApiError(
      detail
        ? `Could not ${action}: ${detail}`
        : `Could not ${action} (HTTP ${response.status}). Please retry.`,
      response.status,
    );
  }

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(`The server returned an unreadable response while trying to ${action}. Please retry.`);
  }
}

async function readErrorDetail(response: Response): Promise<string | null> {
  try {
    const body = (await response.json()) as unknown;
    if (!isRecord(body)) return null;
    if (typeof body.detail === "string" && body.detail.trim()) return body.detail.trim();
    if (isRecord(body.detail) && typeof body.detail.message === "string") {
      return body.detail.message.trim() || null;
    }
    if (typeof body.message === "string" && body.message.trim()) return body.message.trim();
  } catch {
    // The generic HTTP message below is safer than exposing a non-JSON body.
  }
  return null;
}

function readRange(
  raw: UnknownRecord,
  minKey: string,
  maxKey: string,
  exactKeys: string[] | null,
  options: { allowLegacyZeroAsUnknown?: boolean } = {},
): { min: number; max: number } | null {
  const minRaw = raw[minKey];
  const maxRaw = raw[maxKey];
  if (minRaw !== undefined || maxRaw !== undefined) {
    const min = positiveNumber(minRaw, minKey);
    const max = positiveNumber(maxRaw, maxKey);
    ensureRangeOrder(min, max, `${minKey} range`);
    return { min, max };
  }

  for (const exactKey of exactKeys ?? []) {
    if (raw[exactKey] === undefined || raw[exactKey] === null) continue;
    if (options.allowLegacyZeroAsUnknown && raw[exactKey] === 0) return null;
    const exact = positiveNumber(raw[exactKey], exactKey);
    return { min: exact, max: exact };
  }
  return null;
}

function normalizePowerProfile(value: unknown): number[] {
  if (value === undefined || value === null) return [];
  if (!Array.isArray(value)) {
    throw new ApiError("The generated workout has a malformed power profile. Please retry.");
  }
  return value.map((item, index) => {
    if (typeof item !== "number" || !Number.isFinite(item) || item < 0) {
      throw new ApiError(`The generated workout has an invalid power profile value at position ${index + 1}.`);
    }
    return item;
  });
}

function positiveNumber(value: unknown, label: string): number {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw new ApiError(`The generated workout has an invalid ${label}. Please retry.`);
  }
  return value;
}

function positiveInteger(value: unknown, label: string): number {
  const parsed = positiveNumber(value, label);
  if (!Number.isInteger(parsed)) {
    throw new ApiError(`The generated workout has an invalid ${label}. Please retry.`);
  }
  return parsed;
}

function nonEmptyString(value: unknown, label: string): string {
  if (typeof value !== "string" || !value.trim()) {
    throw new ApiError(`The generated workout has an invalid ${label}. Please retry.`);
  }
  return value.trim();
}

function optionalNonEmptyString(value: unknown): string | null {
  if (value === undefined || value === null) return null;
  if (typeof value !== "string" || !value.trim()) {
    throw new ApiError("The generated workout has invalid block metadata. Please retry.");
  }
  return value.trim();
}

function optionalNumber(value: unknown): number | null {
  if (value === undefined || value === null) return null;
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new ApiError("The generated workout has malformed numeric metadata. Please retry.");
  }
  return value;
}

function optionalPositiveInteger(value: unknown): number | null {
  if (value === undefined || value === null) return null;
  if (typeof value !== "number" || !Number.isInteger(value) || value <= 0) return null;
  return value;
}

function optionalString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function integerFromRange(value: number, min: number, max: number): number {
  if (!Number.isFinite(value) || value < min || value > max) {
    throw new ApiError("A generated segment has an invalid display intensity. Please retry.");
  }
  return Math.round(value);
}

function ensureRangeOrder(min: number, max: number, label: string) {
  if (max < min) {
    throw new ApiError(`The generated workout has an invalid ${label}. Please retry.`);
  }
}

function isRecord(value: unknown): value is UnknownRecord {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}
