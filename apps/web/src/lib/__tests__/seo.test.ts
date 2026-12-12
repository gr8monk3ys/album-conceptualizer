import { describe, expect, it } from "vitest";

import robots from "@/app/robots";
import sitemap from "@/app/sitemap";
import { AI_CRAWLERS, PRIVATE_PATHS, SITE_URL, pageMetadata, structuredData } from "@/lib/site";

describe("robots.txt", () => {
  const result = robots();
  const rules = Array.isArray(result.rules) ? result.rules : [result.rules];

  it("points at the sitemap on the canonical host", () => {
    expect(result.sitemap).toBe("https://album-conceptualizer.lscaturchio.xyz/sitemap.xml");
  });

  it("lets every crawler read the public pages but not the private ones", () => {
    const all = rules.find((rule) => rule.userAgent === "*");
    expect(all?.allow).toBe("/");
    expect(all?.disallow).toEqual(PRIVATE_PATHS);
    expect(PRIVATE_PATHS).toEqual(expect.arrayContaining(["/api/", "/app/", "/share/", "/sign-in"]));
  });

  it("names the AI search bots and repeats the private paths for them", () => {
    const named = rules.find((rule) => rule.userAgent !== "*");
    expect(named?.userAgent).toEqual(AI_CRAWLERS);
    expect(AI_CRAWLERS).toEqual(
      expect.arrayContaining(["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended"]),
    );
    expect(named?.disallow).toEqual(PRIVATE_PATHS);
  });
});

describe("sitemap.xml", () => {
  it("lists only the public pages, on the canonical host", () => {
    const urls = sitemap().map((entry) => entry.url);
    expect(urls).toEqual([
      SITE_URL,
      `${SITE_URL}/support`,
      `${SITE_URL}/privacy`,
      `${SITE_URL}/terms`,
    ]);
    for (const entry of sitemap()) expect(entry.lastModified).toBeTruthy();
  });
});

describe("pageMetadata", () => {
  it("gives each page its own canonical URL and share card", () => {
    const meta = pageMetadata("/privacy", "Privacy Policy", "How data is handled.");
    expect(meta.alternates?.canonical).toBe("/privacy");
    expect(meta.openGraph).toMatchObject({
      url: "/privacy",
      siteName: "Album Conceptualizer",
      images: [{ url: "/opengraph-image", width: 1200, height: 630 }],
    });
  });
});

describe("structured data", () => {
  const graph = structuredData()["@graph"];

  it("describes the app as free web software made by Lorenzo", () => {
    const app = graph.find((node) => node["@type"] === "WebApplication");
    expect(app).toMatchObject({
      url: `${SITE_URL}/`,
      operatingSystem: "Web",
      offers: { price: "0", priceCurrency: "USD" },
      creator: { "@id": "https://lscaturchio.xyz/#person" },
    });
  });

  it("carries the canonical Person entity", () => {
    const person = graph.find((node) => node["@type"] === "Person");
    expect(person).toMatchObject({ "@id": "https://lscaturchio.xyz/#person", url: "https://lscaturchio.xyz" });
  });
});
