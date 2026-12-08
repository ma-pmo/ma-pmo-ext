// Same-origin pass-through to the API, for one container that serves both (the public demo):
// with MA_PMO_API_PROXY=http://127.0.0.1:8000 and MA_PMO_API_BASE=/api the browser talks only
// to the dashboard's own address, so the API needs no public port and no CORS. Off (404)
// unless MA_PMO_API_PROXY is set.
export const dynamic = "force-dynamic";

// what the API reads from a request, and what the browser needs back
const REQUEST_HEADERS = ["accept", "accept-language", "authorization", "content-type", "x-api-key", "x-workspace"];
const RESPONSE_HEADERS = ["cache-control", "content-disposition", "content-type", "www-authenticate"];

async function pass(req: Request, { params }: { params: { path: string[] } }) {
  const target = (process.env.MA_PMO_API_PROXY || "").replace(/\/+$/, "");
  if (!target) return new Response("Not found", { status: 404 });
  const url = new URL(req.url);
  const headers = new Headers();
  for (const name of REQUEST_HEADERS) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  const hasBody = !["GET", "HEAD"].includes(req.method);
  let res: Response;
  try {
    res = await fetch(`${target}/${params.path.map(encodeURIComponent).join("/")}${url.search}`, {
      method: req.method, headers, cache: "no-store",
      body: hasBody ? await req.arrayBuffer() : undefined,
    });
  } catch {
    return Response.json({ detail: "API unreachable" }, { status: 502 });
  }
  const out = new Headers();
  for (const name of RESPONSE_HEADERS) {
    const value = res.headers.get(name);
    if (value) out.set(name, value);
  }
  return new Response(res.body, { status: res.status, headers: out });
}

export { pass as GET, pass as HEAD, pass as POST, pass as PUT, pass as PATCH, pass as DELETE };
