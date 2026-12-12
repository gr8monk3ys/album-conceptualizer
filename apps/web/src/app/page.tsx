import type { Metadata } from "next";
import Link from "next/link";

import { ExampleAlbum } from "@/components/landing/example-album";
import { Wordmark } from "@/components/wordmark";
import { SiteHeader } from "@/components/site-header";
import { ButtonLink } from "@/components/ui";
import { CREDIT_COSTS } from "@/lib/credit-costs";
import { SITE_DESCRIPTION, pageMetadata, structuredData } from "@/lib/site";
import { FREE_PROJECT_LIMIT, planMonthlyCredits } from "@/server/plan";

const HOME_TITLE = "Album Conceptualizer: plan concept albums that hold together";

export const metadata: Metadata = {
  ...pageMetadata("/", HOME_TITLE, SITE_DESCRIPTION),
  title: { absolute: HOME_TITLE },
};

const MOVES = [
  {
    title: "Plan the arc",
    body: "Start from one idea. Name the album, set its narrative arc and themes, and sketch the sequence in three short steps. An optional AI brainstorm can suggest a direction; you decide what stays.",
  },
  {
    title: "Write inside the sequence",
    body: "Draft sections, lyrics and chords track by track with the whole record in view. The Story bible and the Coherence report show which tracks carry the themes and which ones drift.",
  },
  {
    title: "Hand off to your DAW or generator",
    body: "Export MIDI, ChordPro, MusicXML or JSON, or a handoff pack written for the tool you use next. The blueprint leaves with its structure intact.",
  },
];

const FOOTER_LINKS = [
  { href: "#how-it-works", label: "How it works" },
  { href: "/sign-in", label: "Sign in" },
  { href: "/app", label: "Open your workspace" },
  { href: "/terms", label: "Terms" },
  { href: "/privacy", label: "Privacy" },
  { href: "/support", label: "Support" },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-ground">
      <script
        type="application/ld+json"
        // Static JSON from our own constants; `<` is escaped so no string can close the tag.
        dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData()).replace(/</g, "\\u003c") }}
      />
      <div className="mx-auto flex max-w-[1200px] flex-col px-4 pb-10 pt-4 sm:px-6 md:pt-6">
        <SiteHeader />

        <main className="flex flex-col">
          <section className="grid grid-cols-[minmax(0,1fr)] gap-x-12 gap-y-10 pt-12 md:pt-16 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-start">
            {/* A size container: the headline's display size stays within 11% of this column
                (see --text-display-xl), so it breaks at its two phrases at every width. */}
            <div className="min-w-0 @container">
              {/* Two phrases that each wrap on their own (balanced), so no word is left alone
                  on a line: "Build a / concept album / that actually / holds together." Their
                  width doesn't depend on the font's "0" (unlike ch), so the lines are the same
                  before and after Archivo loads. */}
              <h1 className="type-display text-display-xl break-words text-ink hyphens-auto">
                <span className="inline-block max-w-full">Build a concept album</span>{" "}
                <span className="inline-block max-w-full">that actually holds together.</span>
              </h1>
              {/* Measures on this page are in em (27.5em is 48ch of Archivo), so they hold the
                  same width in the fallback face that shows until Archivo arrives. */}
              <p className="mt-6 max-w-[27.5em] text-base leading-relaxed text-ink-2">
                Album Conceptualizer turns one idea into an album blueprint: a sequence of tracks,
                a narrative arc, the themes each track carries, and lyric and chord drafts for every
                section. Then it hands the record to your DAW without losing the thread.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <ButtonLink href="/sign-in" tone="primary" className="px-5">
                  Start your first album
                </ButtonLink>
                <ButtonLink href="#how-it-works" tone="secondary" className="px-5">
                  See how it works
                </ButtonLink>
              </div>
              {/* What it costs, said plainly before anyone signs up. */}
              <p className="mt-4 max-w-[27.5em] text-sm leading-relaxed text-ink-2">
                The free plan comes with {planMonthlyCredits("free")} credits a month and up to{" "}
                {FREE_PROJECT_LIMIT} albums. Creating an album uses {CREDIT_COSTS.albumCreate}.
              </p>
              <p className="mt-6 max-w-[27.5em] text-sm leading-relaxed text-ink-3">
                Not an audio generator. It plans the record so the audio you make later has
                something to hold on to.
              </p>
            </div>

            <ExampleAlbum className="border-t border-line-strong pt-6 lg:border-t-0 lg:pt-0" />
          </section>

          <section
            aria-labelledby="demo-title"
            className="mt-20 border-t border-line pt-8 md:mt-24"
          >
            <h2 id="demo-title" className="type-display text-2xl text-ink md:text-3xl">
              See it in 43 seconds
            </h2>
            <video
              src="/videos/album-conceptualizer-demo.mp4"
              controls
              playsInline
              preload="metadata"
              aria-label="Album Conceptualizer demo video"
              className="mt-6 block aspect-video w-full max-w-[860px] rounded-sm border border-line bg-raised"
            />
          </section>

          <section
            id="how-it-works"
            aria-labelledby="how-it-works-title"
            className="mt-20 border-t border-line pt-8 md:mt-24"
          >
            <h2 id="how-it-works-title" className="type-display text-2xl text-ink md:text-3xl">
              How it works
            </h2>
            <p className="mt-3 max-w-[35.5em] text-sm leading-relaxed text-ink-2">
              The album is the unit, not the song. Three moves take it from an idea to a session.
            </p>
            <ol className="mt-8 grid grid-cols-1 gap-x-10 gap-y-8 md:grid-cols-3">
              {MOVES.map((move) => (
                <li key={move.title} className="min-w-0 border-t border-line-strong pt-4">
                  <h3 className="text-lg font-semibold text-ink">{move.title}</h3>
                  <p className="mt-2 max-w-[27.5em] text-sm leading-relaxed text-ink-2">{move.body}</p>
                </li>
              ))}
            </ol>
          </section>
        </main>

        <footer className="mt-20 flex flex-col gap-4 border-t border-line pt-4 sm:flex-row sm:items-center sm:justify-between md:mt-24">
          <div className="min-w-0">
            <Wordmark />
            <p className="mt-1 text-xs text-ink-3">Plan concept albums that hold together.</p>
            <p className="mt-1 text-xs text-ink-3">
              Built by{" "}
              <a href="https://lscaturchio.xyz" className="text-ink-2 underline hover:text-ink">
                Lorenzo Scaturchio
              </a>
            </p>
          </div>
          <nav aria-label="Footer">
            <ul className="flex flex-wrap gap-x-2">
              {FOOTER_LINKS.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="inline-flex min-h-11 items-center rounded px-2 text-sm text-ink-2 hover:text-ink hover:underline"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        </footer>
      </div>
    </div>
  );
}
