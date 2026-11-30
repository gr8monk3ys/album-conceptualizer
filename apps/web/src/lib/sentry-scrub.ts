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
// A value runs to the next `&`, `#`, whitespace or quote. A secret key masks all of it; any other
// value is scanned again for pairs nested in it (`next=/reset?token=S`, `a=b=token=S`).
const QUERY_PAIR = /(^|[?&=\s])([^\s=&#?"']+)=([^&#\s"']*)/g;

const isSecretKey = (key: string) =>
  SECRET_KEY.test(key) || (CODE_KEY.test(key) && !STATUS_CODE_KEY.test(key));
const isSecretParam = (key: string) => isSecretKey(key) || QUERY_ONLY_SECRET_KEY.test(key);

function decode(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    // A malformed escape (a lone %E0) makes the whole decode throw: decode the valid escapes one by
    // one and leave the rest, so a secret encoded next to a bad escape is still seen.
    return value.replace(/%[0-9a-f]{2}/gi, (escape) => {
      try {
        return decodeURIComponent(escape);
      } catch {
        return escape;
      }
    });
  }
}

// Nested values are followed this deep (deeper ones that could hold a pair are masked), and the
// scrubbed result is cut to this length.
const MAX_DEPTH = 3;
const MAX_LENGTH = 8192;

/** Any string (URL, transaction name, message, tag) with secret path segments and query values replaced. */
export function scrubString(value: string, depth = 0): string {
  let out = value;
  for (const [pattern, placeholder] of SECRET_PATHS) out = out.replace(pattern, placeholder);
  out = out.replace(QUERY_PAIR, (pair: string, lead: string, key: string, raw: string) => {
    const masked = `${lead}${key}=[Filtered]`;
    try {
      if (isSecretParam(decode(key))) return masked;
      if (depth >= MAX_DEPTH) return /[=?%]/.test(raw) ? masked : pair;
      const nested = scrubString(raw, depth + 1);
      // A value may also be an encoded URL with its own secrets (next=%2Freset%3Ftoken%3DS).
      const decoded = decode(nested);
      if (decoded !== nested && scrubString(decoded, depth + 1) !== decoded) return masked;
      return `${lead}${key}=${nested}`;
    } catch {
      return masked;
    }
  });
  return depth === 0 ? truncate(out) : out;
}

/** Cut after scrubbing, and never inside a %XX escape. */
function truncate(value: string): string {
  if (value.length <= MAX_LENGTH) return value;
  const escapeAt = value.lastIndexOf("%", MAX_LENGTH - 1);
  const cut = escapeAt >= MAX_LENGTH - 2 ? escapeAt : MAX_LENGTH;
  return `${value.slice(0, cut)}…[truncated]`;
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
function scrubEventUnsafe<T extends Event>(event: T): T {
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

/** What is sent when scrubbing fails: that an error happened, and nothing else that could leak. */
function redactedEvent<T extends Event>(event: T): T {
  const minimal: Event = { message: "[Filtered: scrubbing failed]" };
  try {
    const type = event.exception?.values?.[0]?.type;
    Object.assign(minimal, {
      event_id: event.event_id,
      type: event.type,
      timestamp: event.timestamp,
      level: event.level,
      platform: event.platform,
      release: event.release,
      environment: event.environment,
      ...(type ? { exception: { values: [{ type, value: "[Filtered]" }] } } : {}),
    });
  } catch {
    // Even the minimal fields could not be read; the message alone still says an error happened.
  }
  return minimal as T;
}

/** `beforeSend` and `beforeSendTransaction`: no bodies, cookies or auth headers, and no secrets in any string. */
export function scrubEvent<T extends Event>(event: T): T {
  try {
    return scrubEventUnsafe(event);
  } catch {
    return redactedEvent(event);
  }
}

/** `beforeBreadcrumb`: navigation, fetch, xhr and console breadcrumbs carry URLs and logged values. */
export function scrubBreadcrumb(breadcrumb: Breadcrumb): Breadcrumb {
  try {
    return scrubDeep(breadcrumb) as Breadcrumb;
  } catch {
    return { category: breadcrumb.category, level: breadcrumb.level, timestamp: breadcrumb.timestamp, message: "[Filtered]" };
  }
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
