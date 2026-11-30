import * as Sentry from "@sentry/nextjs";

import { sentryEnvironment, tracesSampleRate } from "@/lib/sentry-env";
import { sentryPrivacy } from "@/lib/sentry-scrub";

export function register() {
  const dsn = process.env.SENTRY_DSN ?? process.env.NEXT_PUBLIC_SENTRY_DSN;
  if (!dsn) return;
  Sentry.init({ dsn, environment: sentryEnvironment, tracesSampleRate, ...sentryPrivacy });
}

export const onRequestError = Sentry.captureRequestError;
