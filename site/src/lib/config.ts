export const SITE_TITLE = "NGO Siteseeing";
export const AUTHOR = "Zezhen Wu";
export const REPO = "https://github.com/littlehifive/ngo-siteseeing";
export const DISCLAIMER =
  "A personal project, not connected to the author's employer. Being listed here says nothing about an organisation's work or how it is funded.";

export function issueUrl(title: string, body = ""): string {
  const p = new URLSearchParams({ title, body });
  return `${REPO}/issues/new?${p.toString()}`;
}
