import type { Metadata } from "next";
import { Footer, Nav } from "@/components/Chrome";
import CatalogBrowser from "@/components/catalog/CatalogBrowser";
import { FIRST_SCREEN_TOGGLES, catalogFacets, getCodebook, getSites, toCatalog } from "@/lib/data";

export const metadata: Metadata = { title: "Catalog" };

export default function CatalogPage() {
  const sites = getSites();
  const codebook = getCodebook();
  const items = toCatalog(sites, codebook);
  const toggles = FIRST_SCREEN_TOGGLES.map((id) => ({ id, label: codebook.codes.find((c) => c.id === id)?.label ?? id }));
  return (
    <>
      <Nav />
      <main>
        <header className="mx-auto max-w-[1400px] px-5 pb-6 pt-12 md:px-10 md:pt-16">
          <h1 className="text-5xl font-semibold leading-[1.02] tracking-tighter md:text-6xl">Catalog</h1>
          <p className="mt-4 max-w-[52ch] text-lg leading-relaxed text-muted">
            Every homepage in the study. Filter by what the first screen shows or how the page is designed, then open one to see its
            labels and design.
          </p>
        </header>
        <CatalogBrowser items={items} facets={catalogFacets(codebook)} toggles={toggles} />
      </main>
      <Footer />
    </>
  );
}
