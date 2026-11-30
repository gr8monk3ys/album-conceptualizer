// The browser SDK entry points this app uses. Callers load this module with `import()`;
// named re-exports tree-shake to just these, where `import("@sentry/nextjs")` would pull the
// whole namespace (replay and feedback included) into the chunk.
export { captureException, captureRouterTransitionStart, init } from "@sentry/nextjs";
