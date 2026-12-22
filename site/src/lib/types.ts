export type Position = "first_screen" | "lower" | "one_click" | "absent";
export type Status = "agreed" | "refereed" | "uncertain" | "pending";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Evidence {
  ref: string;
  quote?: string;
  note?: string;
  kind?: "text" | "link" | "image" | "segment";
  box?: Box;
  position?: Position;
}

export interface CodeResult {
  status: Status;
  present?: boolean;
  position?: Position;
  value?: string;
  label?: string;
  reason?: string;
  evidence: Evidence[];
}

export interface Swatch {
  hex: string;
  share: number;
}

export interface Site {
  id: string;
  name: string;
  url: string;
  domain: string;
  coded: boolean;
  /** hand_picked, or the open list the site was drawn from (iati, wikidata) */
  origin?: string;
  captured_at: string;
  page_height: number;
  shot_height: number;
  shots: { thumb: string; first: string; full: string; full_h_px: number; mobile?: string };
  computed: {
    screens: number;
    words: number;
    words_first_screen: number;
    images: number;
    videos: number;
    menu_links: number;
    footer_links: number;
    donate_first_screen: boolean;
    colors_first_screen: Swatch[];
    colorfulness_first_screen: number;
    lightness_first_screen: number;
    complexity_kb_first_screen: number;
    largest_font_first_screen: number;
  };
  codes: Record<string, CodeResult>;
  /** measured design traits; null for captures made before styles were recorded */
  design?: DesignProfile | null;
}

export interface DesignSection {
  role: "header" | "hero" | "section" | "footer";
  kind: "plain" | "tint" | "dark" | "colour" | "image" | "gradient";
  fill: string | null;
  height: number;
  holds: string[];
}

export interface DesignProfile {
  theme: "light" | "dark";
  palette: {
    background: string;
    surface: string | null;
    text: string | null;
    heading: string | null;
    accent: string | null;
    accent_text: string | null;
    swatches: string[];
    dark_bands: number;
  };
  type: {
    heading_font: string | null;
    heading_style: "sans" | "serif" | "mono" | "display" | "unknown";
    body_font: string | null;
    body_style: "sans" | "serif" | "mono" | "display" | "unknown";
    hero_px: number | null;
    section_px: number | null;
    body_px: number | null;
    heading_weight: number | null;
    hero_case: string;
    section_case: string;
    tracking: "tight" | "normal" | "wide";
  };
  buttons: { shape: "square" | "rounded" | "pill" | null; radius_px: number | null; style: "filled" | "outlined" | null; case: string | null; weight: number | null };
  header: { position: string | null; height: number | null; menu_links: number | null };
  hero: {
    layout: string;
    align: "left" | "centred" | "right";
    fill: string | null;
    height: number | null;
    media: string | null;
    subject: string | null;
    leads_with: string | null;
    cta: string | null;
    headline_words: number | null;
  };
  images: { count: number | null; corners: string | null };
  length_screens: number;
  words_per_screen: number;
  sections: DesignSection[];
}

export interface CodeOption {
  value: string;
  label: string;
  definition: string;
}

export interface CodeDef {
  id: string;
  dimension: string;
  label: string;
  type: "presence" | "category" | "text";
  question: string;
  definition: string;
  options?: CodeOption[];
  links?: "one_click" | "on_page";
}

export interface Codebook {
  version: string;
  first_screen_px: number;
  dimensions: Record<string, string>;
  /** kinds of out-of-scope site (codebook 1.0 on), with the plural label used in sentences */
  excluded_as?: { value: string; label: string }[];
  codes: CodeDef[];
}

export interface Summary {
  n_sites: number;
  n_coded: number;
  /** captured sites left out of the site data, by reason */
  set_aside?: Record<string, number>;
  /** out-of-scope sites by kind (codebook 1.0 on); "unknown" when the coders named different kinds */
  out_of_scope_kinds?: Record<string, number>;
  /** exported sites by where they came from */
  sample?: Record<string, number>;
  captured_from?: string;
  captured_to?: string;
  median_screens?: number;
  median_words?: number;
  median_words_first_screen?: number;
  median_images?: number;
  median_menu_links?: number;
  codes: Record<string, Record<string, number>>;
}

export interface ScorecardRow {
  code: string;
  type: string;
  n: number;
  agreement: number;
  kappa: number | null;
  disputes: number;
  referee_sided_with: { coder_a: number; coder_b: number; uncertain: number };
  uncertain: number;
  uncertain_share: number;
  pending: number;
  invalid_evidence_items: number;
  weak: boolean;
}

export interface Scorecard {
  codebook_version: string;
  sites: number;
  agreement_bar: number;
  models: Record<string, string>;
  mean_agreement: number;
  referee_lean?: Record<string, { coder_a: number; coder_b: number; uncertain: number }>;
  referees_agreed?: number;
  disputes?: number;
  codes: ScorecardRow[];
}

/** Slim per-site record sent to the client-side wall. */
export interface Tile {
  id: string;
  name: string;
  domain: string;
  thumb: string;
  color: string;
  headline: string | null;
  /** code id -> position (presence codes) or value (category codes) */
  v: Record<string, string>;
  screens: number;
  hue: number;
}

export type WallMode =
  | { kind: "grid"; sort: "name" | "screens" | "hue" }
  | { kind: "category"; code: string }
  | { kind: "position"; code: string };

export interface StoryStep {
  id: string;
  mode: WallMode;
  title: string;
  body: string;
  /** optional: emphasise tiles whose value for `code` is in `values` */
  highlight?: { code: string; values: string[] };
}

/** Slim per-site record for the catalog's search and filters. */
export interface CatalogItem {
  id: string;
  name: string;
  domain: string;
  thumb: string;
  colors: string[];
  hue: number;
  screens: number;
  headline: string | null;
  /** code id -> position (presence codes) or value (category codes), as on the wall */
  v: Record<string, string>;
  /** design traits: theme, headings, buttons */
  d: { theme?: string; headings?: string; buttons?: string };
}

export interface Facet {
  key: string;
  label: string;
  /** "code" facets read item.v, "design" facets read item.d */
  source: "code" | "design";
  options: { value: string; label: string }[];
}


/** All wall thumbnails in one image (written by the pipeline's export). */
export interface Atlas {
  src: string;
  cols: number;
  w: number;
  h: number;
  width: number;
  height: number;
  index: Record<string, number>;
}
