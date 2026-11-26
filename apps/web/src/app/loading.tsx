/** Shown only if loading passes 300 ms; never holds a page that is ready. */
export default function Loading() {
  return (
    <div className="swish-loader grid place-items-center py-24" role="status" aria-live="polite">
      <svg width="96" height="104" viewBox="0 0 96 104" aria-hidden>
        <rect x="16" y="4" width="64" height="40" fill="var(--surface)" stroke="var(--line)" strokeWidth="3" />
        <rect x="36" y="18" width="24" height="16" fill="none" stroke="var(--line)" strokeWidth="3" />
        <ellipse cx="48" cy="48" rx="22" ry="4.5" fill="none" stroke="var(--orange)" strokeWidth="4" />
        <path d="M28 51 L36 78 M40 52 L42 80 M56 52 L54 80 M68 51 L60 78 M32 64 H64" stroke="var(--ink-soft)" strokeWidth="1.5" fill="none" />
        <g className="swish-ball">
          <circle cx="48" cy="20" r="11" fill="var(--orange)" stroke="#0e0e0e" strokeWidth="2.5" />
          <path d="M37 20h22M48 9v22" stroke="#0e0e0e" strokeWidth="2" />
        </g>
      </svg>
      <p className="mt-4 font-mono text-xs font-semibold uppercase tracking-widest text-ink-soft">Pulling the file…</p>
      <style>{`
        .swish-loader { animation: swish-show 0s 300ms both; }
        @keyframes swish-show { from { visibility: hidden; } to { visibility: visible; } }
        .swish-ball { animation: swish-drop 900ms ease-in infinite; }
        @keyframes swish-drop { 0% { transform: translateY(-14px); } 70% { transform: translateY(48px); opacity: 1; } 100% { transform: translateY(62px); opacity: 0; } }
        @media (prefers-reduced-motion: reduce) { .swish-ball { animation: none; transform: translateY(30px); } }
      `}</style>
    </div>
  );
}
