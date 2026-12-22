"use client";

// The measured design of one homepage: palette, type, buttons and a map of its sections, plus the
// prompt for the companion skill. Clicking a band in the map scrolls the screenshot to it.

import Link from "next/link";
import { motion, useReducedMotion } from "motion/react";
import { Check, Copy } from "@phosphor-icons/react";
import { useState } from "react";
import { bandLabel } from "@/lib/prompt";
import type { DesignProfile, DesignSection } from "@/lib/types";

interface Props {
  design: DesignProfile;
  prompt: string;
  onBand: (y: number) => void;
}

function bandStyle(s: DesignSection, d: DesignProfile): React.CSSProperties {
  if (s.kind === "image")
    return { background: "repeating-linear-gradient(135deg, var(--faint) 0 2px, transparent 2px 7px)", opacity: 0.55 };
  if (s.kind === "gradient") return { background: `linear-gradient(90deg, ${d.palette.accent ?? "var(--faint)"}, ${d.palette.background})` };
  return { background: s.fill ?? d.palette.background };
}

export default function DesignPanel({ design: d, prompt, onBand }: Props) {
  const reduce = useReducedMotion();
  const [copied, setCopied] = useState(false);
  const total = d.sections.reduce((a, s) => a + s.height, 0) || 1;
  const roles = [
    { k: "Page", v: d.palette.background },
    { k: "Surface", v: d.palette.surface },
    { k: "Text", v: d.palette.text },
    { k: "Headings", v: d.palette.heading },
    { k: "Accent", v: d.palette.accent },
  ].filter((r): r is { k: string; v: string } => Boolean(r.v));
  const t = d.type;
  const b = d.buttons;
  const radius = b.shape === "pill" ? 999 : b.shape === "rounded" ? Math.min(b.radius_px ?? 6, 24) : 0;

  async function copy() {
    try {
      await navigator.clipboard.writeText(prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 2200);
    } catch {
      setCopied(false);
    }
  }

  let y = 0;
  let n = 0;
  const bands = d.sections.map((s) => {
    const y0 = y;
    y += s.height;
    if (s.role === "section") n += 1;
    return { s, y0, name: s.role === "section" ? `Section ${n}` : s.role.charAt(0).toUpperCase() + s.role.slice(1) };
  });

  return (
    <section className="mt-14" aria-labelledby="design-h">
      <h2 id="design-h" className="text-2xl font-semibold tracking-tight">
        Design
      </h2>
      <p className="mt-2 max-w-[56ch] text-[15px] leading-relaxed text-muted">
        Measured from the page&rsquo;s styles. Copy the prompt to build your own page in this style with the companion skill.
      </p>

      <div className="mt-7 grid gap-8 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <div className="space-y-7">
          <div>
            <h3 className="text-[13px] text-faint">Palette</h3>
            <ul className="mt-2 grid grid-cols-5 gap-2">
              {roles.map((r, i) => (
                <motion.li
                  key={r.k}
                  initial={reduce ? false : { opacity: 0, y: 8 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.05, duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                >
                  <span className="block aspect-square border border-line" style={{ background: r.v }} />
                  <span className="mt-1 block text-[11px] leading-tight text-faint">{r.k}</span>
                  <span className="block font-mono text-[11px] text-muted">{r.v}</span>
                </motion.li>
              ))}
            </ul>
          </div>

          <div>
            <h3 className="text-[13px] text-faint">Type</h3>
            <p className="mt-2 text-[15px] text-ink">
              {t.heading_font ?? "Unnamed font"} <span className="text-muted">({t.heading_style})</span>
              {t.body_font && t.body_font !== t.heading_font && (
                <>
                  {" "}
                  with {t.body_font} <span className="text-muted">({t.body_style})</span>
                </>
              )}
            </p>
            <dl className="mt-2 flex items-end gap-5">
              {[
                { k: "Hero", px: t.hero_px },
                { k: "Sections", px: t.section_px },
                { k: "Body", px: t.body_px },
              ]
                .filter((x) => x.px)
                .map((x) => (
                  <div key={x.k}>
                    <dd
                      className={`leading-none text-ink ${t.heading_style === "serif" && x.k !== "Body" ? "font-serif" : ""}`}
                      style={{ fontSize: Math.max(12, Math.round((x.px ?? 16) * 0.6)), fontWeight: x.k === "Body" ? 400 : (t.heading_weight ?? 600) }}
                    >
                      Aa
                    </dd>
                    <dt className="mt-1 font-mono text-[11px] text-faint">
                      {x.k} {x.px}px
                    </dt>
                  </div>
                ))}
            </dl>
          </div>

          {b.shape && (
            <div>
              <h3 className="text-[13px] text-faint">Buttons</h3>
              <div className="mt-2 flex items-center gap-3">
                <span
                  className="inline-flex h-9 items-center px-4 text-[13px]"
                  style={{
                    borderRadius: radius,
                    background: b.style === "outlined" ? "transparent" : (d.palette.accent ?? "var(--ink)"),
                    color: b.style === "outlined" ? (d.palette.accent ?? "var(--ink)") : (d.palette.accent_text ?? "var(--bg)"),
                    border: b.style === "outlined" ? `1.5px solid ${d.palette.accent ?? "currentColor"}` : undefined,
                    fontWeight: b.weight ?? 600,
                    textTransform: b.case === "uppercase" ? "uppercase" : undefined,
                  }}
                >
                  Button
                </span>
                <span className="text-[13px] text-muted">
                  {b.style}, {b.shape === "square" ? "square corners" : b.shape === "pill" ? "pill" : `${b.radius_px}px corners`}
                </span>
              </div>
            </div>
          )}
        </div>

        <div>
          <h3 className="text-[13px] text-faint">Sections, top to bottom</h3>
          <ol className="mt-2 border-l border-line">
            {bands.map(({ s, y0, name }, i) => (
              <li key={i}>
                <button
                  type="button"
                  onClick={() => onBand(y0)}
                  className="group grid w-full grid-cols-[44px_minmax(0,1fr)] gap-3 py-[3px] text-left"
                  aria-label={`${bandLabel(s)}. Scroll the screenshot to it.`}
                >
                  <motion.span
                    className="block origin-top border border-line transition-transform group-hover:translate-x-1"
                    style={{ height: Math.max(10, Math.round((s.height / total) * 260)), ...bandStyle(s, d) }}
                    initial={reduce ? false : { scaleY: 0 }}
                    whileInView={{ scaleY: 1 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.06, duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
                  />
                  <span className="self-center text-[12px] leading-snug text-muted group-hover:text-ink">
                    <span className="text-ink">{name}</span>
                    {s.holds.length > 0 && <span>: {s.holds.join(", ")}</span>}
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </div>
      </div>

      <div className="mt-9 border border-line bg-surface p-5">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
          <button
            type="button"
            onClick={copy}
            className="inline-flex h-11 items-center gap-2 bg-accent-fill px-5 text-[15px] font-medium text-accent-ink transition-transform active:scale-[0.98]"
          >
            {copied ? <Check size={18} weight="bold" /> : <Copy size={18} />}
            {copied ? "Copied" : "Copy the prompt"}
          </button>
          <Link href="/skill/" className="text-[15px] text-ink underline decoration-line underline-offset-4 hover:decoration-ink">
            Get the skill
          </Link>
        </div>
        <p className="mt-4 max-w-[60ch] text-[13px] leading-relaxed text-muted">
          The prompt carries design traits, not content. Review what the AI builds for accuracy and accessibility before you publish it,
          and keep the credit line to the organisation that designed the original.
        </p>
        <details className="mt-3 text-[13px]">
          <summary className="cursor-pointer text-ink">Show the prompt</summary>
          <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap border-t border-line pt-3 font-mono text-[12px] leading-relaxed text-muted">{prompt}</pre>
        </details>
      </div>
    </section>
  );
}
