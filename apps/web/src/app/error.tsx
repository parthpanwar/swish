"use client";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="page-in box box-shadow mx-auto max-w-xl p-8">
      <span className="chip chip-red">offline</span>
      <h1 className="mt-4 font-display text-5xl leading-none tracking-[-0.03em]">Shot clock violation.</h1>
      <p className="mt-3 text-ink-soft">
        The SWISH API didn&apos;t answer. Start it with{" "}
        <code className="font-mono text-sm text-ink">uv run uvicorn swish.api.app:app --port 8000</code>.
      </p>
      <p className="mt-2 font-mono text-xs text-ink-soft">{error.message}</p>
      <button onClick={reset} className="btn mt-6">
        Try again
      </button>
    </div>
  );
}
