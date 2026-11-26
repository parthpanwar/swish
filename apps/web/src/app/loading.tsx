/** Shown only if loading passes 300 ms (docs/08 §8.5); the full Verlet-net loader is Phase 7. */
export default function Loading() {
  return (
    <div className="swish-loader grid place-items-center py-24" role="status" aria-live="polite">
      <svg width="88" height="96" viewBox="0 0 88 96" aria-hidden>
        <rect x="14" y="4" width="60" height="38" rx="2" fill="none" stroke="var(--ink-soft)" strokeWidth="2" />
        <ellipse cx="44" cy="44" rx="20" ry="4" fill="none" stroke="var(--red)" strokeWidth="3" />
        <path d="M26 46 L34 72 M38 47 L40 74 M50 47 L48 74 M62 46 L54 72 M30 58 H58" stroke="var(--ink-soft)" strokeWidth="1.2" fill="none" />
        <circle className="swish-ball" cx="44" cy="20" r="10" fill="var(--orange)" />
      </svg>
      <p className="mt-3 font-type text-sm text-ink-soft">Preparing the scouting report…</p>
      <style>{`
        .swish-loader { animation: swish-show 0s 300ms both; }
        @keyframes swish-show { from { visibility: hidden; } to { visibility: visible; } }
        .swish-ball { animation: swish-drop 900ms ease-in infinite; }
        @keyframes swish-drop { 0% { transform: translateY(-14px); } 70% { transform: translateY(46px); opacity: 1; } 100% { transform: translateY(60px); opacity: 0; } }
        @media (prefers-reduced-motion: reduce) { .swish-ball { animation: none; transform: translateY(30px); } }
      `}</style>
    </div>
  );
}
