import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import INITIAL_PRODUCTS from "../src/data/initialProducts.js";

const frontendRoot = resolve(fileURLToPath(new URL("..", import.meta.url)));
const distDirectory = resolve(frontendRoot, "dist");

function normalizeOrigin(value) {
  if (!value?.trim()) return "";

  const candidate = /^https?:\/\//i.test(value)
    ? value.trim()
    : `https://${value.trim()}`;

  try {
    const url = new URL(candidate);
    return url.protocol === "http:" || url.protocol === "https:"
      ? url.origin
      : "";
  } catch {
    return "";
  }
}

const siteOrigin = normalizeOrigin(
  process.env.VITE_SITE_URL ||
    process.env.VERCEL_PROJECT_PRODUCTION_URL ||
    process.env.RENDER_EXTERNAL_HOSTNAME,
);

let robots = "User-agent: *\nAllow: /\n";

if (siteOrigin) {
  const productUrls = INITIAL_PRODUCTS
    .map((product) => product.id)
    .filter((id) => Number.isInteger(Number(id)))
    .map((id) => `${siteOrigin}/product/${id}`);
  const urls = [`${siteOrigin}/`, ...productUrls];
  const sitemap = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...urls.map((url) => `  <url><loc>${url}</loc></url>`),
    "</urlset>",
    "",
  ].join("\n");

  writeFileSync(resolve(distDirectory, "sitemap.xml"), sitemap, "utf8");
  robots += `Sitemap: ${siteOrigin}/sitemap.xml\n`;
} else {
  console.warn(
    "No production domain configured. Set VITE_SITE_URL to generate sitemap.xml.",
  );
}

writeFileSync(resolve(distDirectory, "robots.txt"), robots, "utf8");
