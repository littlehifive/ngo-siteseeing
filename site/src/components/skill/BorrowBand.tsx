"use client";

// Homepage closing band: points readers from the findings to the catalog and the design skill.

import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import { ArrowRight, DownloadSimple } from "@phosphor-icons/react";
import { asset } from "@/lib/asset";

interface Item {
  id: string;
  name: string;
  thumb: string;
  colors: string[];
}

const EASE = [0.16, 1, 0.3, 1] as const;

export default function BorrowBand({ sites }: { sites: Item[] }) {
  const reduce = useReducedMotion();
  return (
    <section className="border-t border-line">
      <div className="mx-auto grid max-w-[1400px] items-center gap-12 px-5 py-20 md:grid-cols-[1fr_1.2fr] md:px-10 md:py-28">
        <div className="max-w-[520px]">
          <h2 className="text-4xl font-semibold leading-[1.05] tracking-tighter md:text-5xl">Start your homepage from one you like</h2>
          <p className="mt-5 max-w-[48ch] text-[17px] leading-relaxed text-muted">
            Every homepage in the catalog has a measured design profile and a ready prompt for a companion Claude skill.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              href="/skill/"
              className="inline-flex items-center gap-2 bg-accent-fill px-5 py-3 text-[15px] font-medium text-accent-ink transition-transform active:translate-y-px"
            >
              <DownloadSimple size={18} weight="bold" />
              Get the skill
            </Link>
            <Link href="/catalog/" className="inline-flex items-center gap-2 border border-line px-5 py-3 text-[15px] text-ink hover:border-ink">
              Browse the catalog
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {sites.map((s, i) => (
            <motion.li
              key={s.id}
              className={i % 2 ? "sm:translate-y-6" : ""}
              initial={reduce ? false : { opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.6, delay: (i % 4) * 0.07 + Math.floor(i / 4) * 0.12, ease: EASE }}
            >
              <Link href={`/site/${s.id}/`} className="group block" aria-label={`${s.name}: open its design profile`}>
                <span className="block overflow-hidden border border-line">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={asset(s.thumb)}
                    alt=""
                    loading="lazy"
                    width={480}
                    height={300}
                    className="block aspect-[16/10] w-full object-cover object-top transition-transform duration-500 group-hover:scale-[1.04]"
                  />
                </span>
                <span className="flex h-1.5" aria-hidden>
                  {s.colors.map((c, j) => (
                    <span key={j} className="flex-1" style={{ background: c }} />
                  ))}
                </span>
              </Link>
            </motion.li>
          ))}
        </ul>
      </div>
    </section>
  );
}
