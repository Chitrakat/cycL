export const HOME_COPY = {
  headline: "Your ride, already planned.",
  supporting: "Pick a length, a workout type and start riding.",
} as const;

export const ABOUT_COPY = {
  paragraphs: [
    {
      title: "What it is",
      body: "Cyc.ly is a workout generator for indoor riders. Cyc.ly turns a few ride preferences into a structured workout, with intervals and targets ready before you start pedaling. ",
    },
    {
      title: "How it is made",
      body: "A React and TypeScript interface calls a Python backend that assembles each session from structured workout templates and training data.",
    },
    {
      title: "Why it exists",
      body: "I grew up in Nepal, where riding was never a plan. I rode mountain bikes on trails that went straight up into the hills, and towns and into roads that any Nepali living there would. The first time I came to the US to study, I felt displaced in a way I did not expect. The mountains were gone, and so were the trails I had learned on. But the love of cycling did not leave me. \n Naturally, I started riding indoors. I kept training, and I kept showing up, but without the hills of Nepal, almost every ride turned into guesswork. How hard should I push? Is 30 minutes enough? I missed the mountains, and I missed the feeling of a ride with a purpose. \n Cyc.ly is my answer to that. Planning should not take the energy I need for traning. I wanted the structure of a coached session without waiting for a coach, so the ride is ready before I start.",
    },
  ],
  stack: "React · TypeScript · Tailwind CSS · Python",
} as const;
