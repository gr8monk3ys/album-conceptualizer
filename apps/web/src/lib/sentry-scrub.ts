import type { Breadcrumb, Event, init } from "@sentry/nextjs";

// What must never reach Sentry: request bodies, cookies and auth headers, share-link tokens
// (/share/<token>, /api/share/<token>) and the sign-in secrets NextAuth puts in query strings
// (the email link's token and email, OAuth's code and state).
const SECRET_PATHS: Array<[RegExp, string]> = [[/\/share\/[^/?#\s"']+/g, "/share/[token]"]];
const QUERY_ONLY_SECRET_KEY = /^(key|sig|signature|state|email)$/i;
const DROPPED_HEADERS = new Set(["authorization", "cookie", "set-cookie"]);
// Masks otp, otpCode, verificationCode, reset_code, refreshToken, ...; a status or error code is
// exempt from the `code` rule only (token_error_code is still masked).
const SECRET_KEY = /token|password|secret|authorization|cookie|otp/i;
const CODE_KEY = /code$/i;
const STATUS_CODE_KEY = /(^|[._-])(status|error)[_.-]?code$/i;
// The value stops at `?` and `=` too, so a pair nested in a value (`next=/reset?token=S`,
// `a=b=token=S`) is scanned on its own.
const QUERY_PAIR = /(^|[?&=\s])([^\s=&#?"']+)=([^&#?=\s"']*)/g;

const isSecretKey = (key: string) =>
  SECRET_KEY.test(key) || (CODE_KEY.test(key) && !STATUS_CODE_KEY.test(key));
const isSecretParam = (key: string) => isSecretKey(key) || QUERY_ONLY_SECRET_KEY.test(key);

function decode(key: string): string {
  try {
    return decodeURIComponent(key);
  } catch {
    return key;
  }
}

/** Any string (URL, transaction name, message, tag) with secret path segments and query values replaced. */
export function scrubString(value: string): string {
  let out = value;
  for (const [pattern, placeholder] of SECRET_PATHS) out = out.replace(pattern, placeholder);
  return out.replace(QUERY_PAIR, (pair: string, lead: string, key: string, raw: string) => {
    if (isSecretParam(decode(key))) return `${lead}${key}=[Filtered]`;
    // A kept value may be an encoded URL with its own secrets (next=%2Freset%3Ftoken%3DS).
    const decoded = decode(raw);
    return decoded !== raw && scrubString(decoded) !== decoded ? `${lead}${key}=[Filtered]` : pair;
  });
}

/** Sentry sends request.query_string as a string, an object, or an array of [key, value] pairs. */
export function scrubQueryString(qs: unknown): unknown {
  if (typeof qs === "string") return scrubString(qs);
  if (Array.isArray(qs)) {
    return qs.map((pair) =>
      Array.isArray(pair) && typeof pair[0] === "string" && isSecretParam(pair[0]) ? [pair[0], "[Filtered]"] : pair,
    );
  }
  if (qs !== null && typeof qs === "object") {
    return Object.fromEntries(Object.entries(qs).map(([key, value]) => [key, isSecretParam(key) ? "[Filtered]" : value]));
  }
  return qs;
}

/** Every string in the value scrubbed, and every value under a secret-looking key replaced. */
function scrubDeep(value: unknown): unknown {
  if (typeof value === "string") return scrubString(value);
  if (Array.isArray(value)) return value.map(scrubDeep);
  if (value === null || typeof value !== "object") return value;
  return Object.fromEntries(
    Object.entries(value).map(([key, inner]) => [key, isSecretKey(key) ? "[Filtered]" : scrubDeep(inner)]),
  );
}

/** `beforeSend` and `beforeSendTransaction`: no bodies, cookies or auth headers, and no secrets in any string. */
export function scrubEvent<T extends Event>(event: T): T {
  if (event.request) {
    const request = { ...event.request };
    delete request.data;
    delete request.cookies;
    if (request.query_string !== undefined) {
      request.query_string = scrubQueryString(request.query_string) as typeof request.query_string;
    }
    if (request.headers) {
      request.headers = Object.fromEntries(
        Object.entries(request.headers).filter(([name]) => !DROPPED_HEADERS.has(name.toLowerCase())),
      );
    }
    event.request = request;
  }
  return scrubDeep(event) as T;
}

/** `beforeBreadcrumb`: navigation, fetch, xhr and console breadcrumbs carry URLs and logged values. */
export function scrubBreadcrumb(breadcrumb: Breadcrumb): Breadcrumb {
  return scrubDeep(breadcrumb) as Breadcrumb;
}

/** Spread into every `Sentry.init`. */
export const sentryPrivacy = {
  dataCollection: {
    userInfo: false,
    cookies: false,
    httpBodies: [],
    httpHeaders: { request: { deny: ["authorization", "cookie"] }, response: { deny: ["set-cookie"] } },
  },
  beforeSend: scrubEvent,
  beforeSendTransaction: scrubEvent,
  beforeBreadcrumb: scrubBreadcrumb,
} satisfies Partial<Parameters<typeof init>[0]>;
