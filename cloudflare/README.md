# Deploying the C-- Web Studio to Cloudflare

The site is split across two Cloudflare products:

| Part | Cloudflare product | Source | What it serves |
|---|---|---|---|
| Frontend | **Pages** (`cmm-studio`) | `cloudflare/pages/` | The six pre-rendered pages, 404 page, CSS/JS/fonts, assets, the spec PDF, `robots.txt`, `sitemap.xml`, `_headers` (CSP and caching) |
| Backend | **Python Worker** (`cmm-api`) | `cloudflare/api/` | `/api/run`, `/api/check`, `/api/transpile`, `/api/ast`, `/api/tokens`, `/api/presets` |

```
browser ──► Pages (cmm-studio.pages.dev) ──/api/*──► Pages Function ──service binding──► Worker cmm-api (Python, runs cmm/)
```

The Pages Function in `pages/functions/api/[[path]].js` forwards `/api/*` to the
Worker over a service binding, so the browser talks to a single origin and the
site's `connect-src 'self'` security policy keeps working. The Worker runs the
same `cmm` package and `web/compiler_service.py` as `web/server.py`, so results
are identical to the local server.

## Requirements

- A free Cloudflare account
- Node.js 18+ (for `npx wrangler`)
- Python 3.10+ (to run the build script)

## Deploy (first time)

Run these from the repository root.

```bash
# 1. Log in to Cloudflare (opens the browser once)
npx wrangler login

# 2. Build both parts. Use the URL your Pages project will get;
#    it becomes the canonical URL in the page tags and the sitemap.
python3 cloudflare/build.py --site-url https://cmm-studio.pages.dev

# 3. Deploy the backend first (the Pages binding points at it)
cd cloudflare/api && npx wrangler deploy && cd ../..

# 4. Create the Pages project once, then deploy the frontend
cd cloudflare/pages
npx wrangler pages project create cmm-studio --production-branch main
npx wrangler pages deploy
cd ../..
```

Wrangler prints the live URL at the end of step 4.

If the project name `cmm-studio` is already taken on `pages.dev`, Cloudflare
gives the project a different subdomain. In that case, rerun step 2 with that
URL and redeploy (step 4, without the `project create` line), so the canonical
links and sitemap point at the right address.

## Updating the site

```bash
python3 cloudflare/build.py --site-url https://cmm-studio.pages.dev
(cd cloudflare/api && npx wrangler deploy)      # only if cmm/ or web/compiler_service.py changed
(cd cloudflare/pages && npx wrangler pages deploy)
```

## Custom domain

In the Cloudflare dashboard open **Workers & Pages → cmm-studio → Custom domains**,
add the domain, then rebuild with `--site-url https://your-domain` and redeploy Pages.

## Search engine verification

The build reads the same variables as the Python server:

```bash
GOOGLE_SITE_VERIFICATION=<token> BING_SITE_VERIFICATION=<token> \
  python3 cloudflare/build.py --site-url https://cmm-studio.pages.dev
```

`GOOGLE_SITE_VERIFICATION_FILE=google1234abcd.html` writes the HTML verification file instead.

## Test locally with Cloudflare's runtime

```bash
python3 cloudflare/build.py --site-url http://127.0.0.1:8788
(cd cloudflare/api && npx wrangler dev --port 8787) &
(cd cloudflare/pages && npx wrangler pages dev --port 8788)
# open http://127.0.0.1:8788
```

## Limits to know about

- **CPU time on the free Workers plan is 10 ms per request.** Checking, AST and
  token requests and short programs fit easily. Long-running programs (close to
  the playground's 100,000-step budget) can exceed it, and Cloudflare then ends
  the request with an error. The Workers Paid plan raises the limit to 30 s by
  default.
- Programs cannot read input: `input()` reports end-of-input, as on the Python server.
- `cloudflare/pages/dist/` and the copied `cloudflare/api/src/cmm/` are build
  output and are not committed; always run `build.py` before deploying.
