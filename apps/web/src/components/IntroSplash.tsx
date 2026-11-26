"use client";

import { useEffect, useRef } from "react";
import { Ball } from "@/components/Ball";

const KEY = "swish-intro-seen";
const MAX_MS = 4000; // the intro never holds the page longer than this
// The ball's size in the splash: 64-104px, about three quarters of the rim's width.
const BALL_SIZE = "clamp(64px, 20vw, 104px)";

/** Runs before first paint (inline, parser-blocking): decide whether the intro plays. It is
 *  skipped once seen this session, and always for prefers-reduced-motion. Without JS the
 *  splash never shows (it is display:none unless html[data-intro="play"]). */
const DECIDE = `(function(){try{var d=document.documentElement;if(sessionStorage.getItem("${KEY}")||matchMedia("(prefers-reduced-motion: reduce)").matches)return;d.dataset.intro="play"}catch(e){}})();`;

function done() {
  document.documentElement.dataset.intro = "done";
  try {
    sessionStorage.setItem(KEY, "1");
  } catch {}
}

/** The hoop drawn twice at the same size and position: the back layer sits behind the ball,
 *  the front layer (front of the rim and the net) in front, so the ball drops *through*. */
function Hoop({ layer, netRef }: { layer: "back" | "front"; netRef?: React.Ref<SVGGElement> }) {
  return (
    <svg viewBox="0 0 240 230" className="w-[min(62vw,300px)] overflow-visible" aria-hidden>
      {layer === "back" ? (
        <>
          <rect x="20" y="4" width="200" height="120" fill="var(--surface)" stroke="var(--line)" strokeWidth="5" />
          <rect x="82" y="52" width="76" height="52" fill="none" stroke="var(--line)" strokeWidth="5" />
          <rect x="114" y="124" width="12" height="14" fill="var(--line)" />
          {/* back half of the rim */}
          <path d="M64 140 A56 9 0 0 1 176 140" fill="none" stroke="var(--orange)" strokeWidth="7" />
        </>
      ) : (
        <>
          <g
            ref={netRef}
            style={{ transformOrigin: "120px 140px", transformBox: "view-box" }}
            fill="none"
            stroke="var(--ink-soft)"
            strokeWidth="2.4"
          >
            <path d="M66 140 L84 214 M86 141 L96 216 M106 142 L110 218 M134 142 L130 218 M154 141 L144 216 M174 140 L156 214" />
            <path d="M70 160 Q120 172 170 160 M76 184 Q120 194 164 184 M82 206 Q120 214 158 206" />
          </g>
          {/* front half of the rim; measured to aim the drop */}
          <path data-rim d="M64 140 A56 9 0 0 0 176 140" fill="none" stroke="var(--orange)" strokeWidth="7" />
        </>
      )}
    </svg>
  );
}

/** Intro: the ball drops through the hoop, the net snaps, then the same ball flies into the
 *  "o" of "payroll" (#hero-ball) while the splash fades. About 2 s; any click or key skips. */
export function IntroSplash() {
  const bg = useRef<HTMLDivElement>(null);
  const back = useRef<HTMLDivElement>(null);
  const front = useRef<HTMLDivElement>(null);
  const ball = useRef<HTMLDivElement>(null);
  const net = useRef<SVGGElement>(null);

  useEffect(() => {
    const html = document.documentElement;
    const els = [bg.current, back.current, front.current, ball.current, net.current];
    if (html.dataset.intro !== "play" || els.some((e) => !e)) return;
    const b = ball.current!;
    const anims: Animation[] = [];
    let finished = false;
    // False once this effect is cleaned up (React dev runs effects twice); a cancelled run must
    // not end the intro that the next run is playing.
    let alive = true;

    const finish = () => {
      if (finished) return;
      finished = true;
      anims.forEach((a) => a.cancel());
      window.removeEventListener("keydown", finish);
      done();
    };
    window.addEventListener("keydown", finish);
    // Hard cap: browsers freeze animations in background tabs, so never hold the page longer
    // than this even if the animation timeline is paused.
    const cap = window.setTimeout(() => {
      if (alive) finish();
    }, MAX_MS);

    const run = async () => {
      const rim = front.current!.querySelector<SVGElement>("[data-rim]")!.getBoundingClientRect();
      // Measure the ball's resting spot without its off-screen starting offset. The drop
      // animation starts in this same frame, so the ball never paints there.
      b.style.transform = "none";
      const start = b.getBoundingClientRect();
      const BALL = start.height;
      const rimY = rim.top - (start.top + BALL / 2); // ball centre at the rim line
      const below = rimY + BALL * 1.2;

      // 1. Drop from above the screen, through the rim and the net.
      const drop = b.animate(
        [
          { transform: `translateY(${-start.top - BALL * 1.5}px)`, easing: "cubic-bezier(.55,0,.9,.45)" },
          { transform: `translateY(${rimY}px)`, offset: 0.6, easing: "cubic-bezier(.15,.55,.35,1)" },
          { transform: `translateY(${below}px)` },
        ],
        { duration: 950, fill: "forwards" },
      );
      anims.push(drop);
      anims.push(
        net.current!.animate(
          [
            { transform: "scaleY(1)" },
            { transform: "scaleY(1.32) scaleX(.9)", offset: 0.45 },
            { transform: "scaleY(.9) scaleX(1.03)", offset: 0.75 },
            { transform: "scaleY(1)" },
          ],
          { duration: 520, delay: 560, easing: "ease-out" },
        ),
      );
      await drop.finished;
      if (!alive) return;

      // 2. Hoop and backdrop fade; the ball flies into the "o" of payroll.
      const fade = (el: HTMLElement, duration: number, delay = 0) =>
        el.animate([{ opacity: 1 }, { opacity: 0 }], { duration, delay, fill: "forwards", easing: "ease-out" });
      anims.push(fade(back.current!, 240), fade(front.current!, 240));
      const target = document.getElementById("hero-ball")?.getBoundingClientRect();
      const visible = !!target && target.bottom > 0 && target.top < window.innerHeight;
      if (target && visible) {
        const now = b.getBoundingClientRect();
        const dx = target.left + target.width / 2 - (now.left + now.width / 2);
        const dy = target.top + target.height / 2 - (now.top + now.height / 2);
        const scale = target.width / now.width;
        const fly = b.animate(
          [
            { transform: `translateY(${below}px)` },
            {
              transform: `translate(${dx * 0.5}px, ${below + dy * 0.5 - 90}px) scale(${(1 + scale) / 2}) rotate(-190deg)`,
              offset: 0.55,
            },
            { transform: `translate(${dx}px, ${below + dy}px) scale(${scale}) rotate(-360deg)` },
          ],
          { duration: 760, easing: "cubic-bezier(.45,0,.2,1)", fill: "forwards" },
        );
        anims.push(fly, fade(bg.current!, 520, 220));
        await fly.finished;
        if (!alive) return;
      } else {
        const out = fade(bg.current!, 300);
        anims.push(out, fade(b, 300));
        await out.finished;
        if (!alive) return;
      }
      finish();
    };
    run().catch(() => {
      if (alive) finish();
    });
    return () => {
      alive = false;
      window.clearTimeout(cap);
      window.removeEventListener("keydown", finish);
      anims.forEach((a) => a.cancel());
    };
  }, []);

  return (
    <>
      <script dangerouslySetInnerHTML={{ __html: DECIDE }} />
      <div id="intro" role="presentation" onClick={done} className="fixed inset-0 z-50 cursor-pointer overflow-hidden">
        <div ref={bg} className="intro-bg absolute inset-0" />
        <div ref={back} className="absolute inset-0 flex flex-col items-center justify-center">
          <Hoop layer="back" />
          <p className="mt-10 font-mono text-xs font-semibold uppercase tracking-[0.25em] text-ink-soft">
            Building the next contender…
          </p>
        </div>
        {/* The ball starts above the hoop; the effect drops it from off-screen. */}
        <div
          ref={ball}
          className="absolute left-1/2 top-1/2 will-change-transform"
          style={{
            width: BALL_SIZE,
            height: BALL_SIZE,
            marginLeft: `calc(${BALL_SIZE} / -2)`,
            marginTop: -260,
            transform: "translateY(-120vh)",
          }}
        >
          <Ball fill />
        </div>
        <div ref={front} className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <Hoop layer="front" netRef={net} />
          {/* same height as the caption, so both hoop layers line up */}
          <p aria-hidden className="invisible mt-10 font-mono text-xs font-semibold uppercase tracking-[0.25em]">
            Building the next contender…
          </p>
        </div>
        <span className="sr-only">Loading SWISH</span>
      </div>
    </>
  );
}
