// Forwards every /api/* request to the cmm-api Python Worker over the
// service binding declared in ../../wrangler.toml, so the browser only ever
// calls its own origin.
export async function onRequest({ request, env }) {
  if (!env.API) {
    return Response.json(
      { success: false, error: "API service binding is not configured (see cloudflare/README.md)" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
  return env.API.fetch(request);
}
