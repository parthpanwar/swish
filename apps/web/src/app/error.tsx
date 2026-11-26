"use client";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="page-in sheet tape mx-auto max-w-lg p-8 text-center">
      <span className="stamp text-red" style={{ fontSize: 16 }}>
        offline
      </span>
      <h1 className="mt-4 font-display text-4xl tracking-wide text-navy">THE ARCHIVE DIDN&apos;T ANSWER</h1>
      <p className="mt-2 text-ink-soft">
        The SWISH API may not be running. Start it with <code className="font-mono text-sm">uv run uvicorn swish.api.app:app --port 8000</code>.
      </p>
      <p className="mt-2 font-mono text-xs text-ink-soft">{error.message}</p>
      <button onClick={reset} className="mt-6 rounded bg-navy px-4 py-2 font-type text-sm text-paper-raised">
        Try again
      </button>
    </div>
  );
}
