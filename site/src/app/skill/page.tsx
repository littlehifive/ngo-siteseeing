import fs from "node:fs";
import path from "node:path";
import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, DownloadSimple } from "@phosphor-icons/react/dist/ssr";
import { Footer, Nav } from "@/components/Chrome";
import SkillHeroVisual from "@/components/skill/SkillHeroVisual";
import { asset } from "@/lib/asset";
import { REPO } from "@/lib/config";
import { getSites } from "@/lib/data";
import { SKILL_NAME } from "@/lib/prompt";

export const metadata: Metadata = { title: "Design skill" };

interface Example {
  site: string;
  org: string;
  shot: string;
  html: string;
}

function readExample(): Example | null {
  const p = path.join(process.cwd(), "public", "examples", "example.json");
  return fs.existsSync(p) ? (JSON.parse(fs.readFileSync(p, "utf8")) as Example) : null;
}

const STEPS = [
  { verb: "Choose", body: "Find a homepage you like in the catalog and open it." },
  { verb: "Copy", body: "Under Design, copy the prompt. It lists the page's colours, type sizes, button shape, hero and sections." },
  { verb: "Build", body: "Paste it into Claude with the skill turned on, fill in a few facts about your organisation, and send." },
];

export default function SkillPage() {
  const sites = getSites().filter((s) => s.design);
  const example = readExample();
  const exampleSite = example ? sites.find((s) => s.id === example.site) : undefined;
  const heroSites = (exampleSite ? [exampleSite] : []).concat(sites.filter((s) => s.id !== exampleSite?.id)).slice(0, 3);
  return (
    <>
      <Nav />
      <main>
        <section className="mx-auto grid max-w-[1400px] items-center gap-12 px-5 pb-16 pt-12 md:grid-cols-[1fr_1.1fr] md:px-10 md:pt-16">
          <div className="max-w-[560px]">
            <h1 className="text-5xl font-semibold leading-[1.02] tracking-tighter md:text-6xl">Build your homepage in a style you like</h1>
            <p className="mt-6 max-w-[46ch] text-lg leading-relaxed text-muted">
              A Claude skill that turns any homepage in the catalog into a starting design for your own organisation.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-3">
              <a
                href={asset(`skill/${SKILL_NAME}.zip`)}
                download
                className="inline-flex items-center gap-2 bg-accent-fill px-5 py-3 text-[15px] font-medium text-accent-ink transition-transform active:translate-y-px"
              >
                <DownloadSimple size={18} weight="bold" />
                Download the skill
              </a>
              <Link href="/catalog/" className="inline-flex items-center gap-2 border border-line px-5 py-3 text-[15px] text-ink hover:border-ink">
                Browse the catalog
                <ArrowRight size={16} />
              </Link>
            </div>
          </div>
          <SkillHeroVisual
            sites={heroSites.map((s) => ({ id: s.id, name: s.name, thumb: s.shots.thumb, design: s.design! }))}
            example={example && exampleSite ? { shot: example.shot, org: example.org, from: exampleSite.name } : null}
          />
        </section>

        <section className="border-t border-line">
          <div className="mx-auto max-w-[1400px] px-5 py-20 md:px-10">
            <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">How it works</h2>
            <ol className="mt-10 max-w-[880px]">
              {STEPS.map((s) => (
                <li key={s.verb} className="grid gap-2 py-5 md:grid-cols-[200px_minmax(0,1fr)] md:gap-10">
                  <span className="text-3xl font-semibold tracking-tight text-accent">{s.verb}</span>
                  <p className="max-w-[56ch] text-lg leading-relaxed text-muted">{s.body}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="border-t border-line bg-surface">
          <div className="mx-auto max-w-[1400px] px-5 py-20 md:px-10">
            <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">Install</h2>
            <div className="mt-10 grid grid-cols-[minmax(0,1fr)] gap-12 md:grid-cols-2">
              <div>
                <h3 className="text-xl font-medium">Claude.ai and the desktop app</h3>
                <ol className="mt-4 list-decimal space-y-2 pl-5 text-[15px] leading-relaxed text-muted marker:text-faint">
                  <li>Download the zip file. Keep it zipped.</li>
                  <li>
                    Open your skills in Claude: <span className="text-ink">Customize, then Skills</span>, or{" "}
                    <span className="text-ink">Plugins</span> in newer versions.
                  </li>
                  <li>Choose Add, then upload the zip.</li>
                  <li>Turn the skill on.</li>
                </ol>
                <p className="mt-4 max-w-[52ch] text-[14px] leading-relaxed text-faint">
                  Skills need a paid plan with code execution turned on. On Team and Enterprise plans an owner may need to allow them.
                </p>
              </div>
              <div>
                <h3 className="text-xl font-medium">Claude Code</h3>
                <p className="mt-4 text-[15px] leading-relaxed text-muted">Unzip into your skills folder:</p>
                <pre className="mt-3 overflow-x-auto border border-line bg-bg p-4 font-mono text-[13px] leading-relaxed text-ink">
                  {`unzip ${SKILL_NAME}.zip -d ~/.claude/skills/`}
                </pre>
                <p className="mt-4 text-[15px] leading-relaxed text-muted">
                  Then paste a prompt from any homepage&rsquo;s page. Claude Code saves the result as an HTML file.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="border-t border-line">
          <div className="mx-auto grid max-w-[1400px] gap-12 px-5 py-20 md:grid-cols-2 md:px-10">
            <div>
              <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">What it borrows</h2>
              <ul className="mt-6 space-y-2 text-lg text-muted">
                <li>The layout and order of sections</li>
                <li>The colour roles and the mood they set</li>
                <li>The type scale and the style of the fonts</li>
                <li>The button shape and the hero&rsquo;s arrangement</li>
              </ul>
            </div>
            <div>
              <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">What it never takes</h2>
              <ul className="mt-6 space-y-2 text-lg text-muted">
                <li>The organisation&rsquo;s name, except in a footer credit</li>
                <li>Its logo, photos or illustrations</li>
                <li>Its words, figures or quotes</li>
              </ul>
            </div>
          </div>
        </section>

        <section className="border-t border-line">
          <div className="mx-auto max-w-[1400px] px-5 py-20 md:px-10">
            <h2 className="text-3xl font-semibold tracking-tight md:text-4xl">Before you publish</h2>
            <div className="mt-6 max-w-[64ch] space-y-4 text-lg leading-relaxed text-muted">
              <p>
                The skill produces a draft. Replace every placeholder with your own facts and photos, check the page for accuracy and
                accessibility, and confirm the licence of any font you keep.
              </p>
              <p>
                Keep the footer credit. Designers at the original organisation made the choices you are borrowing, and the credit says so.
                Do not present your page as connected to theirs.
              </p>
              <p>
                <a className="text-ink underline decoration-line underline-offset-4 hover:decoration-ink" href={`${REPO}/tree/main/skill/${SKILL_NAME}`}>
                  Read the skill&rsquo;s source
                </a>
              </p>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
