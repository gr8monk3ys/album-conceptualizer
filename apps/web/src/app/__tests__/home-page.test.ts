import fs from "node:fs";
import path from "node:path";

import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import HomePage from "@/app/page";

describe("home page demo", () => {
  const html = renderToStaticMarkup(createElement(HomePage));
  const video = html.match(/<video\b[^>]*>/)?.[0] ?? "";

  it("shows the voiced demo with controls and a name", () => {
    expect(video).toContain('src="/videos/album-conceptualizer-demo.mp4"');
    expect(video).toMatch(/\scontrols=""/);
    expect(video).toMatch(/\splaysInline=""/);
    expect(video).toContain('preload="metadata"');
    expect(video).toContain('aria-label="Album Conceptualizer demo video"');
  });

  it("puts the demo right under the hero, before How it works", () => {
    expect(html).toContain("See it in 43 seconds");
    expect(html.indexOf("<video")).toBeGreaterThan(html.indexOf("<h1"));
    expect(html.indexOf("<video")).toBeLessThan(html.indexOf('id="how-it-works"'));
  });

  it("points at an MP4 that is in public/", () => {
    const file = path.join(__dirname, "..", "..", "..", "public", "videos", "album-conceptualizer-demo.mp4");
    expect(fs.readFileSync(file).subarray(4, 8).toString("latin1")).toBe("ftyp");
  });
});
