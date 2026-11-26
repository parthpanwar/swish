/** A basketball set into a word, like the reference's circled photos: an orange ball inside a
 *  volt ring with an ink outline. Sized in em so it sits on the text's x-height, unless `fill`
 *  (the intro splash sizes its box). */
export function Ball({
  id,
  fill = false,
  className = "",
}: {
  id?: string;
  fill?: boolean; // fill the parent box instead of sitting in a line of text
  className?: string;
}) {
  return (
    <svg
      id={id}
      viewBox="0 0 100 100"
      aria-hidden
      className={`${fill ? "block h-full w-full" : "inline-block h-[0.82em] w-[0.82em] align-[-0.06em]"} ${className}`}
    >
      <circle cx="50" cy="50" r="47" fill="var(--volt)" stroke="var(--line)" strokeWidth="5" />
      <circle cx="50" cy="50" r="33" fill="var(--orange)" stroke="#0e0e0e" strokeWidth="4" />
      <g fill="none" stroke="#0e0e0e" strokeWidth="3.5" strokeLinecap="round">
        <path d="M17 50h66" />
        <path d="M50 17v66" />
        <path d="M27 26c10 8 10 40 0 48" />
        <path d="M73 26c-10 8-10 40 0 48" />
      </g>
    </svg>
  );
}
