"use client";

import "./globals.css";

import RootError from "./error";

// Replaces the root layout when it fails, so it brings its own <html> and <body>; the root
// error page reports the error.
export default function GlobalError(props: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <html lang="en">
      <body>
        <RootError {...props} />
      </body>
    </html>
  );
}
