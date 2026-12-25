# How to write a seedhost.org content page

Pages live in `C:/Users/angel/Documents/SeedHost-Web/pages/<section>/<slug>.html` (section = `guides` or `compare`).
The build wraps your fragment in the site layout, which already adds: site header and footer, breadcrumb, the `<h1>`
(from meta), the lede paragraph under it, a "Last updated" date, a table of contents built from your `<h2>`s, a
**Download SeedHost** box at the end, and a "Related" list from `related`. JSON-LD (Article, BreadcrumbList, FAQPage)
is generated for you. **Do not write any of those yourself.**

## File format

```html
<!--meta
title: How to Host a Minecraft Server with Friends (Free, on Your PC)
description: 110-160 characters. Says exactly what the reader gets, includes the main search phrase once, no hype.
h1: How to host a Minecraft server with friends
lede: One or two plain sentences that directly answer the search (Google often lifts this as the snippet).
kind: guide
updated: 2026-12-13
primary: how to host a minecraft server with friends
related: /guides/minecraft-server-without-port-forwarding, /guides/keep-minecraft-server-online, /download
-->
<p>Body starts here...</p>
<h2 id="short-kebab-id">Section heading in sentence case</h2>
...
<h2 id="faq">FAQ</h2>
<details><summary>Question people actually type?</summary><p>Answer in 1-3 sentences.</p></details>
```

- `title` 20-60 characters ideally (65 hard max). Put the main search phrase near the start. Add "| SeedHost" only if it still fits in 60.
- `kind`: `guide` or `compare`. `updated`: `2026-12-13`.
- `related`: 2-4 root-relative paths from the list below.

## Allowed HTML in the body

`p h2 h3 ul ol li a strong em code kbd br table thead tbody tr th td figure img figcaption aside details summary
section div span blockquote small sup`. No `h1`, `script`, `style`, inline `style=`, event handlers or forms.
Allowed classes only: `note` (tip box on `aside`), `warn` (caution box on `aside`), `steps` (on an `ol` of numbered
steps), `table-wrap` (on a `div` around a wide table), `yes` / `no` / `meh` (on table cells: good / bad / partial),
`sources` (on the `ol` or `ul` listing cited sources), `verdict` (on an `aside` summarising who should pick what),
`quick` (on an `aside` with the short answer near the top).

- Every `<h2>` needs a unique lower-case-dash `id`. Use `<h3>` for sub-steps. Headings in sentence case.
- Images: `<figure><img src="@@shot-group.webp@@" alt="..." width="1180" height="800"><figcaption>... (sample world)</figcaption></figure>`.
  Only these assets exist: `home.webp setup.webp backups.webp appearance.webp app0.webp app1.webp app2.webp shot-group.webp
  shot-waiting.webp shot-sending.webp shot-library.webp shot-console.webp` (descriptions in FACTS.md). Max 2-3 images per page.
- Links: site pages as root-relative paths (`/download`, `/guides/keep-minecraft-server-online`), everything else
  full `https://` URLs. Link to `/download` at least once in the body, plus 2+ other site pages where it genuinely helps.

Site pages that exist (only link to these):
`/`, `/download`, `/features`, `/guides/`,
`/guides/host-minecraft-server-with-friends`, `/guides/minecraft-server-without-port-forwarding`,
`/guides/keep-minecraft-server-online`, `/guides/take-turns-hosting-minecraft-server`,
`/guides/modded-minecraft-server-with-friends`, `/guides/minecraft-java-bedrock-crossplay`,
`/guides/minecraft-server-backups`, `/compare/aternos-alternative`, `/compare/realms-alternative`,
`/compare/e4mc-essential-alternative`, `/guides/playit-gg-minecraft-server`,
`/guides/transfer-minecraft-server-to-another-pc`, `/guides/play-minecraft-lan-over-internet`,
`/guides/fabric-server-setup`, `/compare/minecraft-server-managers`.

## What makes a page rank (and what gets it buried)

1. **Answer the search first.** The lede answers it; the first section gives the short version (an `aside class="quick"`
   with 3-5 bullet points works well). Then the detail.
2. **Be genuinely useful even to someone who never installs SeedHost.** Explain the general options honestly (LAN,
   Realms, rented hosts, self-hosting, port forwarding vs tunnels...), then show how SeedHost does it. Google's helpful
   content system demotes pages that are only an ad.
3. **Specific beats generic.** Real menu names from FACTS.md ("Sharing -> Group -> Keep this group online"), real
   file names (`server.properties`, `mods/`), real port numbers (Java 25565 TCP, Bedrock 19132 UDP). No filler.
4. **Honest limits.** Say clearly when SeedHost is not the right tool (needs a PC that's on; Java servers; unsigned builds;
   Windows/Linux only). Honesty builds trust and links.
5. **FAQ with 4-6 real questions** phrased the way people type them (use the search suggestions given in your task).
6. **Length:** guides ~1,000-1,600 words; comparisons ~1,000-1,500. No padding to hit a number.
7. **Never invent facts.** SeedHost facts only from FACTS.md / the docs folder. Facts about other products (prices,
   limits, features) only from pages you actually fetched, with a numbered `<ol class="sources">` at the end
   (`<li><a href="https://...">Page title</a>, checked 13 Dec 2026</li>`) and `<sup>[1]</sup>` markers. General
   Minecraft knowledge (default port, what LAN does) needs no citation.

## Voice

Plain, friendly and direct, like a friend who runs servers explaining it at the table. Second person ("you"). Short
paragraphs (1-3 sentences). US English. Straight quotes and apostrophes. No hype, no exclamation marks, no emojis,
almost no em dashes, no "Whether you're...", "In today's...", "Let's dive in", "game-changer", "seamless", "robust",
"effortless", "unlock", "ultimate", "journey", "crucial", "landscape". Don't end sections with a slogan. Don't bold
random phrases. Name things exactly as the app does.

## Check your work

Run `python C:/Users/angel/Documents/SeedHost-Web/tools/lint_pages.py <your files>` until every file says `ok` with no
errors; fix warnings where reasonable (AI-sounding words, em dashes, missing FAQ). **Do not run build.py, git, or edit any
file outside your own pages** (other writers are working in the same folder).
