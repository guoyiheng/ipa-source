const ALLOWED_HOSTS = new Set([
  "github.com",
  "objects.githubusercontent.com",
  "raw.githubusercontent.com",
  "avatars.githubusercontent.com",
  "files.catbox.moe",
]);

const PASS_HEADERS = [
  "content-type",
  "content-length",
  "content-range",
  "accept-ranges",
  "etag",
  "last-modified",
  "content-disposition",
];

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "Range, If-None-Match",
  "Access-Control-Expose-Headers": "Content-Length, Content-Range, Accept-Ranges, ETag",
};

export async function onRequest({ request }) {
  const url = new URL(request.url);
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: CORS });
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Method not allowed", { status: 405, headers: CORS });
  }

  const raw = url.searchParams.get("u");
  if (!raw) {
    return new Response("Missing u parameter", { status: 400, headers: CORS });
  }

  let target;
  try {
    target = new URL(raw);
  } catch {
    return new Response("Invalid u parameter", { status: 400, headers: CORS });
  }
  if (target.protocol !== "https:" || !ALLOWED_HOSTS.has(target.hostname)) {
    return new Response("Host not allowed", { status: 403, headers: CORS });
  }

  const upstreamHeaders = new Headers({
    "User-Agent":
      "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
    Accept: "*/*",
  });
  const range = request.headers.get("Range");
  if (range) upstreamHeaders.set("Range", range);
  const ifNoneMatch = request.headers.get("If-None-Match");
  if (ifNoneMatch) upstreamHeaders.set("If-None-Match", ifNoneMatch);

  let upstream;
  try {
    upstream = await fetch(target.toString(), {
      method: "GET",
      headers: upstreamHeaders,
      redirect: "follow",
    });
  } catch {
    return new Response("Upstream fetch failed", { status: 502, headers: CORS });
  }

  const headers = new Headers(CORS);
  for (const key of PASS_HEADERS) {
    const value = upstream.headers.get(key);
    if (value) headers.set(key, value);
  }
  headers.set("Cache-Control", "public, max-age=86400");
  headers.set("X-Content-Type-Options", "nosniff");
  if (/\.ipa$/i.test(target.pathname)) {
    const name = decodeURIComponent(target.pathname.split("/").pop() || "app.ipa")
      .replace(/["\\]/g, "");
    headers.set("Content-Disposition", `attachment; filename="${name}"`);
  }

  if (upstream.status === 304) {
    if (upstream.body) await upstream.body.cancel();
    return new Response(null, { status: 304, headers });
  }
  if (request.method === "HEAD") {
    if (upstream.body) await upstream.body.cancel();
    return new Response(null, { status: upstream.status, headers });
  }
  return new Response(upstream.body, { status: upstream.status, headers });
}
