import type { Metadata } from "next";

/**
 * The one public host for search engines and AI assistants. The app is also served on a
 * vivancedata.com twin; every canonical, sitemap and share URL points here instead.
 */
export const SITE_URL = "https://album-conceptualizer.lscaturchio.xyz";
export const SITE_NAME = "Album Conceptualizer";
export const SITE_DESCRIPTION =
  "Plan a concept album that holds together: a narrative arc, a Story bible, lyrics and chords for every track, and a clean handoff to your DAW.";

/** Signed-in, per-user or token-only routes that search engines should not crawl. */
export const PRIVATE_PATHS = ["/api/", "/app/", "/share/", "/sign-in", "/engine/"];

/** The public pages, for the sitemap. */
export const PUBLIC_PATHS = ["/", "/support", "/privacy", "/terms"];

/** Search and answer-engine crawlers, named so a later `*` change can't lock them out. */
export const AI_CRAWLERS = [
  "OAI-SearchBot",
  "ChatGPT-User",
  "GPTBot",
  "Claude-SearchBot",
  "Claude-User",
  "ClaudeBot",
  "PerplexityBot",
  "Perplexity-User",
  "Google-Extended",
  "Applebot-Extended",
  "Bingbot",
  "DuckAssistBot",
  "Amzn-SearchBot",
  "MistralAI-User",
];

// app/opengraph-image.tsx. A page that sets its own openGraph replaces the root one, so the
// card names the image itself.
const SHARE_IMAGE = { url: "/opengraph-image", width: 1200, height: 630, alt: SITE_NAME };

/** Title, description, canonical URL and share card for one public page. */
export function pageMetadata(path: string, title: string, description: string): Metadata {
  return {
    title,
    description,
    alternates: { canonical: path },
    openGraph: { type: "website", siteName: SITE_NAME, url: path, title, description, images: [SHARE_IMAGE] },
    twitter: { card: "summary_large_image", title, description, images: [SHARE_IMAGE] },
  };
}

const PERSON = {
  "@type": "Person",
  "@id": "https://lscaturchio.xyz/#person",
  name: "Lorenzo Scaturchio",
  url: "https://lscaturchio.xyz",
  sameAs: ["https://github.com/gr8monk3ys", "https://linkedin.com/in/lorenzo-scaturchio"],
};

/** schema.org JSON-LD for the home page: the app, the site and who made them. */
export function structuredData() {
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "WebApplication",
        "@id": `${SITE_URL}/#app`,
        name: SITE_NAME,
        description: SITE_DESCRIPTION,
        url: `${SITE_URL}/`,
        applicationCategory: "MultimediaApplication",
        operatingSystem: "Web",
        // The free plan is the only price the code knows; paid plans are priced in Stripe.
        offers: { "@type": "Offer", name: "Free plan", price: "0", priceCurrency: "USD" },
        creator: { "@id": PERSON["@id"] },
      },
      {
        "@type": "WebSite",
        "@id": `${SITE_URL}/#website`,
        name: SITE_NAME,
        url: `${SITE_URL}/`,
        publisher: { "@id": PERSON["@id"] },
      },
      PERSON,
    ] as Array<Record<string, unknown>>,
  };
}
