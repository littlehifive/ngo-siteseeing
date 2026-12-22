"use client";

// The skill page's hero visual: a catalogued homepage and the draft the skill built from its profile,
// or, before an example exists, a few homepages with their measured palettes.

import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import { ArrowRight } from "@phosphor-icons/react";
import { asset } from "@/lib/asset";
import type { DesignProfile } from "@/lib/types";

interface Props {
  sites: { id: string; name: string; thumb: string; design: DesignProfile }[];
  example: { shot: string; org: string; from: string } | null;
}

const EASE = [0.16, 1, 0.3, 1] as const;

function Palette({ d }: { d: DesignProfile }) {
  const cs = [d.palette.background, d.palette.surface, d.palette.text, d.palette.heading, d.palette.accent].filter(Boolean) as string[];
  return (
    <span className="flex h-2" aria-hidden>
      {cs.map((c, i) => (
        <span key={i} className="flex-1" style={{ background: c }} />
      ))}
    </span>
  );
}

export default function SkillHeroVisual({ sites, example }: Props) {
  const reduce = useReducedMotion();
  if (example && sites[0]) {
    const src = sites[0];
    return (
      <div className="relative grid grid-cols-[minmax(0,0.8fr)_auto_minmax(0,1fr)] items-center gap-3 md:gap-5">
        <motion.figure initial={reduce ? false : { opacity: 0, x: -24 }} animate={{ opacity: 1, x: 0 }} transition={{ duration: 0.7, ease: EASE }}>
          <Link href={`/site/${src.id}/`} className="block border border-line">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={asset(src.thumb)} alt={`First screen of the ${src.name} homepage`} className="block aspect-[16/10] w-full object-cover object-top" />
          </Link>
          <Palette d={src.design} />
          <figcaption className="mt-2 text-[13px] text-muted">The {example.from} homepage</figcaption>
        </motion.figure>
        <motion.span initial={reduce ? false : { opacity: 0, scale: 0.6 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.45, duration: 0.4, ease: EASE }} className="text-accent">
          <ArrowRight size={28} weight="bold" />
        </motion.span>
        <motion.figure initial={reduce ? false : { opacity: 0, x: 24 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.6, duration: 0.7, ease: EASE }}>
          <div className="border border-line">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={asset(example.shot)} alt={`A draft homepage for ${example.org}, built by the skill from the profile`} className="block aspect-[16/10] w-full object-cover object-top" />
          </div>
          <figcaption className="mt-2 text-[13px] text-muted">A draft for {example.org}, a made-up charity</figcaption>
        </motion.figure>
      </div>
    );
  }
  return (
    <div className="relative mx-auto h-[360px] w-full max-w-[620px] md:h-[440px]">
      {sites.map((s, i) => (
        <motion.figure
          key={s.id}
          className="absolute w-[64%] border border-line bg-bg"
          style={{ left: `${i * 18}%`, top: `${i * 22}%`, zIndex: i + 1 }}
          initial={reduce ? false : { opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 * i, duration: 0.7, ease: EASE }}
        >
          <Link href={`/site/${s.id}/`} className="block">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={asset(s.thumb)} alt={`First screen of the ${s.name} homepage`} className="block aspect-[16/10] w-full object-cover object-top" />
            <Palette d={s.design} />
          </Link>
        </motion.figure>
      ))}
    </div>
  );
}
