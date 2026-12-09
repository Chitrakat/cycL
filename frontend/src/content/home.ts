export const HOME_COPY = {
  headline: "Your ride, already planned.",
  supporting: "Pick a length, a workout type and start riding.",
} as const;

export const ABOUT_COPY = {
  paragraphs: [
    {
      title: "What it is",
      body: "Cyc.ly turns a few ride preferences into a structured workout, with intervals and targets ready before you start pedaling.",
    },
    {
      title: "How it is made",
      body: "A React and TypeScript interface calls a Python backend that assembles each session from structured workout templates and training data.",
    },
    {
      title: "Why it exists",
      body: "Planning should not consume the energy meant for training. Cyc.ly removes that extra step and keeps the path from idea to ride short.",
    },
  ],
  stack: "React · TypeScript · Tailwind CSS · Python",
} as const;
