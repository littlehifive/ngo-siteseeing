import type { NextConfig } from "next";

// GitHub Pages serves the site under /<repo>. Set BASE_PATH=/ngo-siteseeing for that build.
const basePath = process.env.BASE_PATH ?? "";

const config: NextConfig = {
  output: "export",
  trailingSlash: true,
  basePath,
  images: { unoptimized: true },
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
};

export default config;
