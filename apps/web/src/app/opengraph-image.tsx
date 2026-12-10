import { ImageResponse } from "next/og";

// The share card for every public page: the name and the one-line promise, in the app's
// ground, ink and accent. Rendered once at build time.
export const alt = "Album Conceptualizer: plan concept albums that hold together";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: 80,
          background: "#151412",
          color: "#efede7",
        }}
      >
        <div style={{ display: "flex", fontSize: 36, fontWeight: 700, letterSpacing: 4 }}>
          ALBUM CONCEPTUALIZER
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ display: "flex", fontSize: 76, fontWeight: 700, lineHeight: 1.05 }}>
            Build a concept album that actually holds together.
          </div>
          <div style={{ display: "flex", marginTop: 32, fontSize: 30, color: "#bdb8ad" }}>
            Narrative arc, Story bible, lyrics and chords, DAW handoff.
          </div>
        </div>
        <div style={{ display: "flex", width: 160, height: 12, background: "#f5c542" }} />
      </div>
    ),
    size,
  );
}
