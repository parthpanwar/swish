import Link from "next/link";

export default function NotFoundPage() {
  return (
    <div className="page-in box box-shadow mx-auto max-w-xl p-8">
      <span className="chip chip-orange">404 · no file</span>
      <h1 className="mt-4 font-display text-5xl leading-none tracking-[-0.03em]">Air ball.</h1>
      <p className="mt-3 text-ink-soft">There is no team or player at this address.</p>
      <Link href="/" className="btn mt-6">
        Back to the board <span aria-hidden>↘</span>
      </Link>
    </div>
  );
}
