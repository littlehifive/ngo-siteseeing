import Link from "next/link";
import { GithubLogo } from "@phosphor-icons/react/dist/ssr";
import { AUTHOR, DISCLAIMER, REPO, SITE_TITLE, issueUrl } from "@/lib/config";

export function Nav() {
  return (
    <header className="relative z-20 border-b border-line">
      <div className="mx-auto flex h-16 max-w-[1400px] items-center justify-between px-5 md:px-10">
        <Link href="/" className="text-[15px] font-semibold tracking-tight text-ink">
          {SITE_TITLE}
        </Link>
        <nav className="flex items-center gap-5 text-[14px] text-muted md:gap-7">
          <Link href="/#wall" className="hidden hover:text-ink md:inline">
            Wall
          </Link>
          <Link href="/#findings" className="hidden hover:text-ink md:inline">
            Findings
          </Link>
          <Link href="/catalog/" className="hover:text-ink">
            Catalog
          </Link>
          <Link href="/skill/" className="hover:text-ink">
            Skill
          </Link>
          <Link href="/method/" className="hover:text-ink">
            Method
          </Link>
          <a href={REPO} className="hidden hover:text-ink sm:inline" aria-label="Source code on GitHub">
            <GithubLogo size={18} weight="regular" />
          </a>
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto grid max-w-[1400px] gap-8 px-5 py-12 text-[14px] text-muted md:grid-cols-[1.4fr_1fr] md:px-10">
        <div className="max-w-[60ch] space-y-3">
          <p className="text-ink">By {AUTHOR}.</p>
          <p>{DISCLAIMER}</p>
          <p>
            AI models assigned and cross-checked every label. Each screenshot shows the homepage on the day it was captured.
          </p>
        </div>
        <div className="space-y-2 md:justify-self-end md:text-right">
          <p>
            <a className="text-ink underline decoration-line underline-offset-4 hover:decoration-ink" href={issueUrl("Correction or removal request")}>
              Request a correction or removal
            </a>
          </p>
          <p>
            <a className="underline decoration-line underline-offset-4 hover:text-ink" href={REPO}>
              Code and data
            </a>
          </p>
          <p>
            <Link className="underline decoration-line underline-offset-4 hover:text-ink" href="/method/">
              Read the method
            </Link>
          </p>
        </div>
      </div>
    </footer>
  );
}
