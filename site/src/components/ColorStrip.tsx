"use client";

// Every first screen reduced to its dominant colours, sorted by hue.
// One observer for the whole strip. The reveal sweeps left to right in a fixed
// time however many columns there are, so 1,000 homepages animate as fast as 100.

import Link from "next/link";
import { useInView, useReducedMotion } from "motion/react";
import { useMemo, useRef, useState } from "react";

export interface StripItem {
  id: string;
  name: string;
  hue: number;
  swatches: { hex: string; share: number }[];
}

const SWEEP = 1.1; // seconds from the first column's start to the last one's

export default function ColorStrip({ items }: { items: StripItem[] }) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.4 });
  const [hover, setHover] = useState<StripItem | null>(null);
  const sorted = useMemo(
    () => [...items].sort((a, b) => (a.hue < 0 ? 999 : a.hue) - (b.hue < 0 ? 999 : b.hue)),
    [items],
  );
  const n = sorted.length;
  // Gaps read well up to a few hundred columns; past that they eat the colour,
  // and a hovered column widens instead so it stays visible.
  const dense = n > 260;
  const shown = reduce || inView;

  return (
    <div>
      <div
        ref={ref}
        className={`flex h-[260px] w-full md:h-[340px] ${dense ? "" : "gap-px"}`}
        onMouseLeave={() => setHover(null)}
      >
        {sorted.map((it, i) => (
          <div
            key={it.id}
            className="relative h-full min-w-0 flex-1 origin-bottom hover:z-[1]"
            style={
              reduce
                ? undefined
                : {
                    transform: shown ? "none" : "scaleY(0)",
                    transition: `transform 0.9s cubic-bezier(0.16,1,0.3,1) ${((i / Math.max(1, n - 1)) * SWEEP).toFixed(3)}s`,
                  }
            }
          >
            <Link
              href={`/site/${it.id}/`}
              tabIndex={dense ? -1 : undefined}
              aria-label={it.name}
              onMouseEnter={() => setHover(it)}
              onFocus={() => setHover(it)}
              className={`flex h-full flex-col outline-offset-0 transition-[translate,scale] duration-300 hover:-translate-y-1.5 ${dense ? "hover:scale-x-[5]" : ""}`}
            >
              {it.swatches.slice(0, 5).map((s, k) => (
                <span key={k} className="block w-full" style={{ background: s.hex, flexGrow: s.share }} />
              ))}
            </Link>
          </div>
        ))}
      </div>
      <p className="mt-3 h-5 font-mono text-[12px] text-muted" aria-live="polite">
        {hover ? hover.name : "Hover over a column to see which homepage it is."}
      </p>
    </div>
  );
}
