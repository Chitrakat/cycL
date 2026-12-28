import { afterEach, describe, expect, it, vi } from "vitest";
import {
  generateWorkoutFromBackend,
  normalizeSegments,
} from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("generated segment timing contract", () => {
  it("rejects a user-visible duration outside five-second steps", () => {
    expect(() =>
      normalizeSegments([
        {
          role: "warmup",
          duration_seconds: 61,
        },
      ]),
    ).toThrow("invalid segment 1 duration");
  });

  it("rejects a generated response whose rounded segments do not total the request", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(
          jsonResponse({
            templates: [
              {
                id: 3,
                workout_type: "HIIT",
                duration_minutes: 30,
                name: "HIIT 30",
              },
            ],
          }),
        )
        .mockResolvedValueOnce(
          jsonResponse({
            ...generatedResponse(),
            segments: [
              { role: "warmup", duration_seconds: 300 },
              { role: "main_set", duration_seconds: 600 },
              { role: "cooldown", duration_seconds: 300 },
            ],
          }),
        ),
    );

    await expect(
      generateWorkoutFromBackend(
        "HIIT",
        30,
        "medium",
        "intermediate",
      ),
    ).rejects.toThrow("duration does not match the requested duration");
  });

  it("returns exact five-second durations for valid generated output", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(
          jsonResponse({
            templates: [
              {
                id: 3,
                workout_type: "HIIT",
                duration_minutes: 30,
                name: "HIIT 30",
              },
            ],
          }),
        )
        .mockResolvedValueOnce(jsonResponse(generatedResponse())),
    );

    const workout = await generateWorkoutFromBackend(
      "HIIT",
      30,
      "medium",
      "intermediate",
    );

    expect(workout.segments.reduce((sum, item) => sum + item.durationSeconds, 0)).toBe(
      1800,
    );
    expect(
      workout.segments.every(
        (item) => item.durationSeconds > 0 && item.durationSeconds % 5 === 0,
      ),
    ).toBe(true);
  });
});

function generatedResponse() {
  return {
    id: 5,
    template_id: 3,
    template_version: 5,
    generation_version: "2.0.0",
    workout_type: "HIIT",
    duration_minutes: 30,
    fitness_level: "intermediate",
    power_profile: [0.3, 0.8, 0.2],
    segments: [
      { role: "warmup", duration_seconds: 300 },
      { role: "main_set", duration_seconds: 1200 },
      { role: "cooldown", duration_seconds: 300 },
    ],
  };
}

function jsonResponse(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  });
}
