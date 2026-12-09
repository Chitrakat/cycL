import { ABOUT_COPY } from "../content/home";

export function AboutScreen({ onClose }: { onClose: () => void }) {
  return (
    <main className="min-h-[100dvh] bg-black px-5 py-6 text-cy-text sm:px-10">
      <div className="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-2xl flex-col">
        <header className="flex items-center justify-between">
          <a
            href="/"
            className="inline-flex items-center font-sans text-lg font-semibold tracking-[-0.03em] text-white"
            onClick={(event) => {
              event.preventDefault();
              onClose();
            }}
          >
            cyc.ly
          </a>
          <button
            type="button"
            onClick={onClose}
            className="font-sans text-sm font-medium text-cy-muted transition-colors hover:text-white"
          >
            Close
          </button>
        </header>

        <section className="my-auto py-16">
          <h1 className="font-sans text-4xl font-semibold tracking-[-0.04em] text-white sm:text-5xl">
            Built for the next ride.
          </h1>
          <div className="mt-12 space-y-10">
            {ABOUT_COPY.paragraphs.map((paragraph) => (
              <section key={paragraph.title}>
                <h2 className="font-sans text-sm font-semibold text-white">{paragraph.title}</h2>
                <p className="mt-3 max-w-[65ch] font-body text-lg leading-relaxed text-white/70">
                  {paragraph.body}
                </p>
              </section>
            ))}
          </div>
          <p className="mt-12 font-sans text-xs font-medium text-cy-muted">{ABOUT_COPY.stack}</p>
        </section>
      </div>
    </main>
  );
}
