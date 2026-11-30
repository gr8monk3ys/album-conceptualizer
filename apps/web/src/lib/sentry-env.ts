// The Sentry environment and trace sample rate, shared by the browser and server inits.
// VERCEL_ENV, not NODE_ENV: preview builds run with NODE_ENV=production. next.config.ts
// inlines NEXT_PUBLIC_VERCEL_ENV so the browser bundle can read it too.
export const sentryEnvironment =
  process.env.NEXT_PUBLIC_VERCEL_ENV || process.env.VERCEL_ENV || process.env.NODE_ENV;

export const tracesSampleRate = sentryEnvironment === "production" ? 0.1 : 1;
