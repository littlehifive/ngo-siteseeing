import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Footer, Nav } from "@/components/Chrome";
import SiteDetail from "@/components/site/SiteDetail";
import { getCodebook, getSite, getSites } from "@/lib/data";
import { buildPrompt } from "@/lib/prompt";

export function generateStaticParams() {
  return getSites().map((s) => ({ id: s.id }));
}

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const site = getSite(id);
  return { title: site ? site.name : "Not found" };
}

export default async function SitePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const site = getSite(id);
  if (!site) notFound();
  const codebook = getCodebook();
  return (
    <>
      <Nav />
      <main>
        <SiteDetail
          site={site}
          codes={codebook.codes}
          dimensions={codebook.dimensions}
          firstScreenPx={codebook.first_screen_px}
          prompt={buildPrompt(site, codebook)}
        />
      </main>
      <Footer />
    </>
  );
}
