"use client";

// Every first screen reduced to its dominant colours, sorted by hue.

import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import { useState } from "react";

export interface StripItem {
  id: string;
  name: string;
  hue: number;
  swatches: { hex: string; share: number }[];
}

export default function ColorStrip({ items }: { items: StripItem[] }) {
  const reduce = useReducedMotion();
  const [hover, setHover] = useState<StripItem | null>(null);
  const sorted = [...items].sort((a, b) => (a.hue < 0 ? 999 : a.hue) - (b.hue < 0 ? 999 : b.hue));
  return (
    <div>
      <div className="flex h-[260px] w-full gap-px md:h-[340px]" onMouseLeave={() => setHover(null)}>
        {sorted.map((it, i) => (
          <motion.div
            key={it.id}
            className="h-full min-w-0 flex-1 origin-bottom"
            initial={reduce ? false : { scaleY: 0 }}
            whileInView={{ scaleY: 1 }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{ duration: 0.9, delay: i * 0.018, ease: [0.16, 1, 0.3, 1] }}
          >
            <Link
              href={`/site/${it.id}/`}
              className="flex h-full flex-col outline-offset-0 transition-transform duration-300 hover:-translate-y-1.5"
              onMouseEnter={() => setHover(it)}
              onFocus={() => setHover(it)}
              aria-label={it.name}
            >
              {it.swatches.slice(0, 5).map((s, k) => (
                <span key={k} className="block w-full" style={{ background: s.hex, flexGrow: s.share }} />
              ))}
            </Link>
          </motion.div>
        ))}
      </div>
      <p className="mt-3 h-5 font-mono text-[12px] text-muted" aria-live="polite">
        {hover ? hover.name : "Hover over a column to see which homepage it is."}
      </p>
    </div>
  );
}
