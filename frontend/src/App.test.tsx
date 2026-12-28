// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("./components/HeroCanvas", () => ({
  HeroCanvas: () => <div aria-hidden="true" />,
}));

import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("workout generation failures", () => {
  it.each([
    {
      name: "network",
      generate: () => Promise.reject(new TypeError("offline")),
      expected: "Could not connect to the workout service to generate workout.",
    },
    {
      name: "API",
      generate: () =>
        Promise.resolve(
          jsonResponse(
            {
              detail: {
                code: "generation_rejected",
                message: "The template is unsafe.",
              },
            },
            422,
          ),
        ),
      expected: "Could not generate workout: The template is unsafe.",
    },
  ])("shows a $name error without creating or launching a workout", async ({
    generate,
    expected,
  }) => {
    const fetchMock = mockWorkoutRequests(generate);
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    const dialog = await openGenerator();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Generate Workout" }),
    );

    expect((await within(dialog).findByRole("alert")).textContent).toContain(expected);
    expect(within(dialog).queryByText("Ready to Ride")).toBeNull();
    expect(
      within(dialog).queryByRole("button", { name: "Start Workout" }),
    ).toBeNull();
    expect(document.querySelector(".live-workout")).toBeNull();
    expect(
      fetchMock.mock.calls.some(([url]) => String(url).includes("/events")),
    ).toBe(false);
    expect(
      fetchMock.mock.calls.some(
        ([url, init]) =>
          String(url).endsWith("/generate") && init?.method === "POST",
      ),
    ).toBe(true);
  });
});

it("preserves the successful preview, launch, and five-second display flow", async () => {
  const fetchMock = mockWorkoutRequests(() =>
    Promise.resolve(jsonResponse(successfulWorkoutResponse())),
  );
  vi.stubGlobal("fetch", fetchMock);
  render(<App />);

  const dialog = await openGenerator();
  fireEvent.click(
    within(dialog).getByRole("button", { name: "Generate Workout" }),
  );

  const startButton = await within(dialog).findByRole("button", {
    name: "Start Workout",
  });
  expect(within(dialog).getByText("Ready to Ride").textContent).toContain("Ready to Ride");
  fireEvent.click(startButton);

  await waitFor(() => {
    expect(screen.getByLabelText("Current zone")).toBeTruthy();
  });
  expect(screen.getByText("5:00", { selector: ".live-timer__value" })).toBeTruthy();
  expect(
    fetchMock.mock.calls.some(([url]) => String(url).includes("/events")),
  ).toBe(false);
});

async function openGenerator() {
  fireEvent.click(screen.getByRole("button", { name: "Generate Workout" }));
  const dialog = await screen.findByRole("dialog");
  await waitFor(() => {
    expect(
      (
        within(dialog).getByRole("button", {
          name: "Generate Workout",
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(false);
  });
  return dialog;
}

function mockWorkoutRequests(
  generate: () => Promise<Response>,
): ReturnType<typeof vi.fn> {
  return vi.fn((url: RequestInfo | URL, init?: RequestInit) => {
    const target = String(url);
    if (target.endsWith("/types")) {
      return Promise.resolve(jsonResponse({ types: ["HIIT"] }));
    }
    if (target.includes("/durations?")) {
      return Promise.resolve(jsonResponse({ durations: [30] }));
    }
    if (target.includes("/templates?")) {
      return Promise.resolve(
        jsonResponse({
          templates: [
            {
              id: 7,
              workout_type: "HIIT",
              duration_minutes: 30,
              name: "HIIT 30",
            },
          ],
        }),
      );
    }
    if (target.endsWith("/generate") && init?.method === "POST") {
      return generate();
    }
    return Promise.reject(new Error(`Unexpected request: ${target}`));
  });
}

function successfulWorkoutResponse() {
  return {
    id: 11,
    template_id: 7,
    template_version: 5,
    generation_version: "2.0.0",
    workout_type: "HIIT",
    duration_minutes: 30,
    fitness_level: "intermediate",
    power_profile: [0.3, 0.8, 0.5, 0.2],
    segments: [
      segment("warmup", 300, 50, 3),
      segment("main_set", 600, 110, 8),
      segment("recovery", 600, 55, 2),
      segment("cooldown", 300, 45, 2),
    ],
  };
}

function segment(
  role: string,
  durationSeconds: number,
  intensity: number,
  rpe: number,
) {
  return {
    role,
    duration_seconds: durationSeconds,
    repetition: 1,
    target_intensity_percent_min: intensity,
    target_intensity_percent_max: intensity + 5,
    cadence_rpm_min: 80,
    cadence_rpm_max: 90,
    rpe,
    intensity_level: rpe,
    training_zone: role,
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
