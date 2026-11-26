import Link from "next/link";

export default function NotFoundPage() {
  return (
    <div className="page-in sheet tape mx-auto max-w-lg p-8 text-center">
      <span className="stamp text-red" style={{ fontSize: 16 }}>
        no file
      </span>
      <h1 className="mt-4 font-display text-4xl tracking-wide text-navy">NOT IN THE ARCHIVE</h1>
      <p className="mt-2 text-ink-soft">There is no team or player at this address.</p>
      <Link href="/" className="mt-6 inline-block font-type text-sm text-navy hover:underline">
        ← Back to the payroll board
      </Link>
    </div>
  );
}
