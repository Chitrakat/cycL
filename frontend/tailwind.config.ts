import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "cy-bg": "#000000",
        "cy-surface": "#191919",
        "cy-text": "#f5f5f5",
        "cy-muted": "#a9a9a9",
        "cy-green": "#5eaa12",
        "cy-orange": "#ff8d28",
        "cy-red": "#ff383c",
      },
      fontFamily: {
        sans: ["Montserrat", "sans-serif"],
        body: ["Manjari", "sans-serif"],
        mono: ['"IBM Plex Mono"', "monospace"],
      },
      boxShadow: {
        neonGreen: "0 0 0 2px rgba(94,170,18,0.35), 0 0 24px rgba(94,170,18,0.45)",
        neonOrange: "0 0 0 2px rgba(255,141,40,0.35), 0 0 24px rgba(255,141,40,0.45)",
        neonRed: "0 0 0 2px rgba(255,56,60,0.35), 0 0 24px rgba(255,56,60,0.45)",
      },
      keyframes: {
        pulseSlow: {
          "0%, 100%": { transform: "scale(1)", opacity: "1" },
          "50%": { transform: "scale(1.03)", opacity: "0.9" },
        },
      },
      animation: {
        pulseSlow: "pulseSlow 1.4s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};

export default config;
