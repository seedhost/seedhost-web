# seedhost.org

Source for the Seed Hosting (SeedHost) website, <https://seedhost.org>. The app itself lives in
[seedhost/seedhost](https://github.com/seedhost/seedhost).

## Making a change

1. Make a branch, edit, and open a pull request against `main`.
2. GitHub builds the site and runs the page checks on every pull request (**Build and check**).
3. Once the owner approves and merges it, the site goes live on seedhost.org automatically (the owner
   confirms each deploy), and the live site is checked again.

Pull requests can't reach the web host: the upload key sits in the `production` environment, which only
`main` can use, and that key can only publish a built site (see `server/seedhost-web-deploy.sh`).

## Files

| File | What it is |
| --- | --- |
| `home.html` | homepage, built to `/` |
| `get.html` | download page, built to `/download` |
| `missing.html` | "Page not found", built to `/404.html` |
| `base.css`, `icons.svg` | tokens, header, buttons, footer and icons for every page, pulled in with `@@base.css@@` |
| `site.css` | styles for every page except the homepage |
| `home.css`, `home.js` | homepage only: the hand-off scene, the stacked feature cards and the rest of the page |
| `blocks.js`, `world-*` | the homepage's Minecraft pictures, and the small WebGL renderer that breaks one into blocks and rebuilds the next |
| `*.avif`, `*.webp`, `*.png`, `seed.ico`, `*.woff2` | images, icons and the font, referenced as `@@name.ext@@` |
| `htaccess.txt` | the host's `.htaccess`: HTTPS and clean-URL redirects, cache and security headers |
| `build.py` | builds `dist/` (what goes live) and standalone `index.html` / `download.html` previews |
| `check.cjs` | page checks (Playwright): layout at seven sizes, every step of the hand-off, links, pages without WebGL or JavaScript, hosting rules |
| `serve.cjs` | local web server that copies the host's rules |
| `review.cjs` | screenshots both pages at five widths for a visual review |
| `studio/` | app screenshots (`capture.mjs`, then `shots.py`) and the homepage's Minecraft pictures (frames in `out/game/`, then `shots.py home`) |
| `server/seedhost-web-deploy.sh` | the script on the web host that publishes an upload or rolls back |
| `deploy.sh` | owner-only manual publish from their PC |

Rules for the pages (keep these when editing):

- Every Download button goes to the download page. The homepage has no video.
- The logo reads SeedHost, one word, without an outline. The homepage text says SeedHost too.
- Homepage pictures are real Minecraft frames, all from one world and, for the hand-off, one camera. No generated or rendered look-alikes.
- The homepage says what the app does in its headline, and the hand-off uses the app's own words and states. When the app's
  Stop or Start steps change, change them in `home.html` and `home.js` too.
- The download page offers Windows and Linux x64. macOS stays "Coming soon" until a real build exists.
- When a new SeedHost release comes out, update the download links in `get.html` and `REL` in `check.cjs` together.
- Call the machine that keeps a group online "an always-on device".

## Preview and check on your computer

Needs Python 3 and Node 22 or newer.

```bash
pip install -r requirements.txt
npm ci
npx playwright install chromium        # on Linux: npx playwright install chrome, and set PW_CHANNEL=chrome
python build.py                        # dist/ plus index.html and download.html you can open directly
node check.cjs                         # checks the standalone pages
node serve.cjs 8765 &                  # the hosted build at http://127.0.0.1:8765
SITE=http://127.0.0.1:8765 node check.cjs   # same checks plus the hosting rules: ends with "Hosting rules OK"
```

## Rolling back

Actions → **Site** → **Run workflow** → `rollback` puts the previous live version back (each further run
goes one version further back). Also revert the bad commit on `main`, or the next merge publishes it again.

## Analytics & Search Console

`build.py` supports cookie-free analytics and webmaster verification with zero code changes via GitHub
Repository Variables (**Settings → Secrets and variables → Actions → Variables**):

| Variable | Format | What it adds to `dist/` |
| --- | --- | --- |
| `CF_BEACON_TOKEN` | 32-char hex token | Cloudflare Web Analytics cookie-free beacon (`static.cloudflareinsights.com`) |
| `GOATCOUNTER_SITE` | subdomain (e.g. `seedhost`) | GoatCounter cookie-free counter (`https://<site>.goatcounter.com`) |
| `GOOGLE_SITE_VERIFICATION` | Google Search Console HTML tag value | `<meta name="google-site-verification" content="...">` |
| `BING_SITE_VERIFICATION` | Bing Webmaster `msvalidate.01` hex code | `<meta name="msvalidate.01" content="...">` |

Unset variables emit nothing. After setting a variable, trigger **Actions → Site → Run workflow → publish**.
