import { HOME_COPY } from "../content/home";
import { HeroCanvas } from "./HeroCanvas";

interface HomeScreenProps {
  hasActiveWorkout: boolean;
  onOpenGenerate: () => void;
  onStartLive: () => void;
  onOpenAbout: () => void;
}

export function HomeScreen({
  hasActiveWorkout,
  onOpenGenerate,
  onStartLive,
  onOpenAbout,
}: HomeScreenProps) {
  return (
    <div className="relative h-[100dvh] min-h-0 overflow-hidden overscroll-none bg-black">
      <HeroCanvas />
      <div
        className="pointer-events-none absolute inset-x-0 top-0 z-10 h-[28dvh] bg-[linear-gradient(to_bottom,rgba(0,0,0,1)_0%,rgba(0,0,0,0.8)_50%,rgba(0,0,0,0)_100%)]"
        aria-hidden="true"
      />
      <div
        className="pointer-events-none absolute inset-x-0 bottom-0 z-10 h-[28dvh] bg-[linear-gradient(to_top,rgba(0,0,0,1)_0%,rgba(0,0,0,1)_18%,rgba(0,0,0,.92)_38%,rgba(0,0,0,.58)_68%,rgba(0,0,0,.18)_88%,rgba(0,0,0,0)_100%)]"
        aria-hidden="true"
      />
      <header className="absolute inset-x-0 top-0 z-30 flex h-20 items-center justify-between gap-2 px-3 sm:px-6 md:px-10">
        <a
          href="/"
          className="inline-flex items-center whitespace-nowrap font-sans text-lg font-semibold tracking-[-0.03em] text-white"
          onClick={(event) => event.preventDefault()}
        >
          cyc.ly
        </a>

        <nav aria-label="Primary" className="flex items-center gap-1.5 sm:gap-3">
          <a
            href="#about"
            onClick={(event) => {
              event.preventDefault();
              onOpenAbout();
            }}
            className="inline-flex items-center whitespace-nowrap px-1 font-sans text-[11px] font-medium text-white/75 transition-colors hover:text-white sm:px-2 sm:text-sm"
          >
            About
          </a>
          {hasActiveWorkout ? (
            <button
              type="button"
              onClick={onStartLive}
              className="whitespace-nowrap rounded-full border border-white/25 px-2.5 py-2 font-sans text-[10px] font-semibold text-white transition-colors hover:border-white/60 sm:px-4 sm:text-xs"
            >
              Resume workout
            </button>
          ) : null}
          <button
            type="button"
            onClick={onOpenGenerate}
            className="whitespace-nowrap rounded-full bg-white px-3 py-2 font-sans text-[10px] font-semibold text-black transition-colors hover:bg-white/85 sm:px-5 sm:text-sm"
          >
            Generate Workout
          </button>
        </nav>
      </header>

      <main className="relative z-20 flex min-h-[100dvh] items-center justify-center px-5 pb-2 pt-20 text-center">
        <div className="max-w-4xl">
          <h1 className="text-balance font-sans text-[clamp(2rem,6vw,4.5rem)] font-semibold leading-[1.02] tracking-[-0.04em] text-white drop-shadow-[0_2px_12px_rgba(0,0,0,0.95)]">
            {HOME_COPY.headline}
          </h1>
          <p className="mx-auto mt-5 max-w-[34ch] text-balance font-body text-[clamp(0.95rem,1.6vw,1.25rem)] font-normal leading-relaxed text-white/65 drop-shadow-[0_2px_8px_rgba(0,0,0,0.9)]">
            {HOME_COPY.supporting}
          </p>
        </div>
      </main>
    </div>
  );
}
