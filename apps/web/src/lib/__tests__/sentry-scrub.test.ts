import type { Breadcrumb, Event } from "@sentry/nextjs";
import { fromPartial } from "@total-typescript/shoehorn";
import { describe, expect, it } from "vitest";

import { scrubBreadcrumb, scrubEvent, scrubString } from "@/lib/sentry-scrub";

const TOKEN = "s3cr3t-link-token";
const SEGMENT = "share";

describe("scrubString", () => {
  it("replaces secret path segments and query values, keeping the rest", () => {
    expect(scrubString(`https://x.test/${SEGMENT}/${TOKEN}?tab=songs#top`)).toBe(`https://x.test/${SEGMENT}/[token]?tab=songs#top`);
    expect(scrubString(`GET /${SEGMENT}/${TOKEN}`)).toBe(`GET /${SEGMENT}/[token]`);
    expect(scrubString(`/x?next=%2Fa&token=${TOKEN}&code=${TOKEN}`)).toBe("/x?next=%2Fa&token=[Filtered]&code=[Filtered]");
    expect(scrubString(`token=${TOKEN}`)).toBe("token=[Filtered]");
    expect(scrubString("/a/b/1?tab=list")).toBe("/a/b/1?tab=list");
  });
});

describe("scrubEvent", () => {
  it("removes bodies, cookies, auth headers and secret keys", () => {
    const scrubbed = scrubEvent(
      fromPartial<Event>({
        request: {
          url: "https://x.test/a",
          data: { password: "hunter2" },
          cookies: { session: "abc" },
          headers: { Authorization: "Bearer abc", Cookie: "a=b", "user-agent": "t" },
        },
        extra: { password: "hunter2", attempt: 1 },
        contexts: { auth: { clientSecret: "s", provider: "x" } },
      }),
    );
    expect(scrubbed.request).toEqual({ url: "https://x.test/a", headers: { "user-agent": "t" } });
    expect(scrubbed.extra).toEqual({ password: "[Filtered]", attempt: 1 });
    expect(scrubbed.contexts).toEqual({ auth: { clientSecret: "[Filtered]", provider: "x" } });
  });

  it("leaves no trace of the token anywhere in an onRequestError-shaped event or a transaction", () => {
    const error = fromPartial<Event>({
      message: `Render failed on /${SEGMENT}/${TOKEN}`,
      transaction: `GET /${SEGMENT}/${TOKEN}`,
      request: { url: `https://x.test/${SEGMENT}/${TOKEN}`, query_string: `token=${TOKEN}`, headers: { referer: `https://x.test/${SEGMENT}/${TOKEN}` } },
      exception: { values: [{ type: "Error", value: `No such link /${SEGMENT}/${TOKEN}` }] },
      tags: { path: `/${SEGMENT}/${TOKEN}` },
      contexts: {
        nextjs: { request_path: `/${SEGMENT}/${TOKEN}`, router_kind: "App Router", route_type: "render" },
        trace: { trace_id: "2", span_id: "1", data: { "url.full": `/${SEGMENT}/${TOKEN}` } },
      },
      breadcrumbs: [{ category: "navigation", data: { from: "/", to: `/${SEGMENT}/${TOKEN}` }, message: `/${SEGMENT}/${TOKEN}` }],
    });
    const transaction = fromPartial<Event>({
      transaction: `GET /${SEGMENT}/${TOKEN}`,
      spans: [
        {
          description: `GET https://x.test/${SEGMENT}/${TOKEN}`,
          data: { "url.full": `https://x.test/${SEGMENT}/${TOKEN}`, "http.url": `/${SEGMENT}/${TOKEN}`, "http.target": `/a?token=${TOKEN}`, "url.query": `?code=${TOKEN}` },
        },
      ],
    });

    for (const event of [error, transaction]) expect(JSON.stringify(scrubEvent(event))).not.toContain(TOKEN);
    expect(scrubEvent(error).contexts?.nextjs).toMatchObject({ request_path: `/${SEGMENT}/[token]` });
  });
});

describe("scrubBreadcrumb", () => {
  it("scrubs navigation, fetch and xhr URLs and messages", () => {
    const crumbs: Breadcrumb[] = [
      { category: "navigation", data: { from: `/${SEGMENT}/${TOKEN}`, to: "/" } },
      { category: "fetch", data: { url: `/api/${SEGMENT}/${TOKEN}`, method: "GET" } },
      { category: "xhr", data: { url: `/api/x?token=${TOKEN}` } },
      { category: "console", message: `opened /${SEGMENT}/${TOKEN}` },
    ];
    expect(JSON.stringify(crumbs.map(scrubBreadcrumb))).not.toContain(TOKEN);
  });
});

describe("request.query_string", () => {
  it("filters secret values in string, object and [key, value] pair forms", () => {
    const scrub = (query_string: NonNullable<Event["request"]>["query_string"]) => scrubEvent(fromPartial<Event>({ request: { url: "https://x.test/a", query_string } })).request?.query_string;
    expect(scrub("code=abc&tab=1&sig=zz")).toBe("code=[Filtered]&tab=1&sig=[Filtered]");
    expect(scrub({ code: "abc", tab: "1", key: "k" })).toEqual({ code: "[Filtered]", tab: "1", key: "[Filtered]" });
    expect(scrub([["code", "abc"], ["tab", "1"], ["signature", "s"]])).toEqual([["code", "[Filtered]"], ["tab", "1"], ["signature", "[Filtered]"]]);
  });
});

describe("secret keys and query values", () => {
  it("masks otpCode, verificationCode and reset_code but keeps status_code and error_code", () => {
    const scrubbed = scrubEvent(fromPartial<Event>({
      extra: { otpCode: "1", verificationCode: "2", reset_code: "3", status_code: 500, error_code: "E42" },
      contexts: { response: { status_code: 502 } },
    }));
    expect(scrubbed.extra).toEqual({ otpCode: "[Filtered]", verificationCode: "[Filtered]", reset_code: "[Filtered]", status_code: 500, error_code: "E42" });
    expect(scrubbed.contexts).toEqual({ response: { status_code: 502 } });
  });

  it("filters secret query values in request.url, breadcrumbs, span URLs and the transaction name", () => {
    const SECRET = "q-s3cr3t";
    const scrubbed = scrubEvent(fromPartial<Event>({
      transaction: `GET /verify?otpCode=${SECRET}&tab=1`,
      request: { url: `https://x.test/verify?verificationCode=${SECRET}&tab=1` },
      breadcrumbs: [
        { category: "navigation", data: { from: `/a?reset_code=${SECRET}`, to: `/b?sig=${SECRET}` } },
        { category: "fetch", data: { url: `https://api.test/x?access_token=${SECRET}&page=2` } },
      ],
      spans: [{ data: { "url.full": `https://api.test/x?key=${SECRET}`, "http.url": `/x?password=${SECRET}` } }],
    }));
    expect(JSON.stringify(scrubbed)).not.toContain(SECRET);
    expect(scrubbed.request?.url).toBe("https://x.test/verify?verificationCode=[Filtered]&tab=1");
    expect(scrubbed.transaction).toBe("GET /verify?otpCode=[Filtered]&tab=1");
  });
});

describe("status and error codes", () => {
  it("exempts them from the code rule only", () => {
    const extra = {
      token_error_code: "t",
      otp_status_code: "o",
      password_errorCode: "p",
      status_code: 500,
      "http.response.status_code": 502,
      errorCode: "E42",
    };
    expect(scrubEvent(fromPartial<Event>({ extra })).extra).toEqual({
      token_error_code: "[Filtered]",
      otp_status_code: "[Filtered]",
      password_errorCode: "[Filtered]",
      status_code: 500,
      "http.response.status_code": 502,
      errorCode: "E42",
    });
  });
});

describe("nested query pairs", () => {
  it("finds a secret pair nested in a kept value, raw or encoded", () => {
    for (const url of ["/login?next=/reset?token=S3CR3T", "/login?next=%2Freset%3Ftoken%3DS3CR3T", "a=b=token=S3CR3T"]) {
      expect(scrubString(url)).not.toContain("S3CR3T");
    }
    expect(scrubString("/login?next=/reset?token=S3CR3T")).toBe("/login?next=/reset?token=[Filtered]");
    expect(scrubString("/login?next=%2Fdecks%3Ftab%3D1")).toBe("/login?next=%2Fdecks%3Ftab%3D1");
  });
});

describe("secret query values", () => {
  it("are masked whole, = and ? included", () => {
    expect(scrubString("token=ab=cd")).toBe("token=[Filtered]");
    expect(scrubString("token=ab?x=1")).toBe("token=[Filtered]");
    expect(scrubString("code=a=b&next=ok")).toBe("code=[Filtered]&next=ok");
    expect(scrubString("/cb?code=a=b&next=ok#top")).toBe("/cb?code=[Filtered]&next=ok#top");
  });
});

describe("scrubber limits", () => {
  it("handles a 10,000-deep chain of pairs without throwing or leaking", () => {
    for (const deep of ["a=".repeat(10_000) + "token=S3CR3T", "a=".repeat(3_000) + "token=S3CR3T"]) {
      expect(() => scrubString(deep)).not.toThrow();
      expect(scrubString(deep)).not.toContain("S3CR3T");
    }
  });

  it("checks a value with a plain nested pair for an encoded secret too", () => {
    expect(scrubString("next=/x?a=1%26token%3DS3CR3T")).not.toContain("S3CR3T");
  });

  it("sends a fully redacted minimal event when scrubbing throws", () => {
    const event = fromPartial<Event>({
      message: "failed for S3CR3T",
      environment: "production",
      release: "1.0.0",
      platform: "javascript",
      exception: { values: [{ type: "TypeError", value: "S3CR3T" }] },
    });
    Object.defineProperty(event, "extra", {
      enumerable: true,
      get() {
        throw new Error("unreadable");
      },
    });
    const scrubbed = scrubEvent(event);
    expect(JSON.stringify(scrubbed)).not.toContain("S3CR3T");
    expect(scrubbed).toMatchObject({
      environment: "production",
      release: "1.0.0",
      platform: "javascript",
      exception: { values: [{ type: "TypeError", value: "[Filtered]" }] },
    });
    expect(scrubbed.extra).toBeUndefined();
  });
});

describe("malformed escapes and truncation", () => {
  it("still finds an encoded secret next to a malformed escape", () => {
    expect(scrubString("next=%2Freset%3Ftoken%3DS3CR3T%E0")).not.toContain("S3CR3T");
    expect(scrubString("/login?next=%2Freset%3Ftoken%3DS3CR3T%E0&tab=1")).toBe("/login?next=[Filtered]&tab=1");
  });

  it("does not leak when the 8 KB cut lands inside an escape", () => {
    const pair = "next=%2Freset%3Ftoken%3DS3CR3T";
    for (let shift = 0; shift < pair.length; shift++) {
      const long = "x".repeat(8192 - shift) + "&" + pair + "&" + "y".repeat(100);
      const scrubbed = scrubString(long);
      expect(scrubbed).not.toContain("S3CR3T");
      expect(scrubbed).not.toMatch(/%[0-9a-f]?…\[truncated\]$/i);
    }
  });
});

describe("truncation", () => {
  it("cuts the scrubbed string before an escape it would split", () => {
    expect(scrubString("x".repeat(8191) + "%2Fabc")).toBe("x".repeat(8191) + "…[truncated]");
    expect(scrubString("x".repeat(8190) + "%2Fabc")).toBe("x".repeat(8190) + "…[truncated]");
    expect(scrubString("x".repeat(8189) + "%2Fabc")).toBe("x".repeat(8189) + "%2F…[truncated]");
  });
});
