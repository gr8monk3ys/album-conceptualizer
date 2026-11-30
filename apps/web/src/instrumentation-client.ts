import type * as SentryBrowser from "@/lib/sentry-browser";
import { sentryEnvironment, tracesSampleRate } from "@/lib/sentry-env";
import { scrubString, sentryPrivacy } from "@/lib/sentry-scrub";

// Sentry runs only when NEXT_PUBLIC_SENTRY_DSN is set, and loads after this file so the SDK
// stays out of the start-up chunks. Errors thrown before it has loaded are buffered and
// reported once it has.
const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN;
const earlyErrors: unknown[] = [];
let sdk: typeof SentryBrowser | undefined;

function bufferError(event: ErrorEvent | PromiseRejectionEvent) {
  if (earlyErrors.length < 10) {
    earlyErrors.push("reason" in event ? event.reason : (event.error ?? event.message));
  }
}

function stopBuffering() {
  window.removeEventListener("error", bufferError);
  window.removeEventListener("unhandledrejection", bufferError);
}

if (dsn) {
  window.addEventListener("error", bufferError);
  window.addEventListener("unhandledrejection", bufferError);
  import("@/lib/sentry-browser").then(
    (loaded) => {
      // The SDK installs its own global handlers in init; ours come off first so nothing is
      // reported twice.
      stopBuffering();
      loaded.init({ dsn, environment: sentryEnvironment, tracesSampleRate, ...sentryPrivacy });
      sdk = loaded;
      for (const error of earlyErrors.splice(0)) loaded.captureException(error);
    },
    stopBuffering,
  );
}

export function onRouterTransitionStart(href: string, navigationType: string) {
  sdk?.captureRouterTransitionStart(scrubString(href), navigationType);
}
