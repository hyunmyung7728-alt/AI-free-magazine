# Global Free Magazine

A static publication that covers AI, the global economy, and the technology industry twice a day (06:00 and 17:00 KST).
The two-column news feed layout in the spirit of The Hacker News, adapted for long-form analysis.

- Site: <https://hyunmyung7728-alt.github.io/global-free-magazine/>
- Articles: `posts/*.md`
- Build: `python3 scripts/build.py` → `_site/`
- Deploy: GitHub Actions → GitHub Pages (`.github/workflows/deploy.yml`)
- Auto-publish: daily at 06:00 and 17:00 KST (`.github/workflows/auto-post.yml` + Gemini API)

## First-time setup (once, in the GitHub web UI)

1. **Turn on Pages** — Settings → Pages → Build and deployment → Source: **GitHub Actions**
2. **Add the Gemini key** — Settings → Secrets and variables → Actions → New repository secret
   - Name: `GEMINI_API_KEY`
   - Value: an API key from <https://aistudio.google.com/apikey>
   - Without the key the site still works; only auto-publishing is skipped.
3. (Optional) Actions → **Daily auto post** → Run workflow to generate a first article immediately.

## Writing an article

Add a Markdown file under `posts/` and push to `main`; it deploys automatically.

```markdown
---
title: "Article title"
date: 2026-12-07 08:00
category: AI · Tech
summary: "Two-sentence summary shown in listings and search results"
tags: [tag1, tag2]
image: ""        # leave empty to auto-generate an SVG cover in the category color
featured: false  # true pins the article to the top of the sidebar "Popular Posts"
---

## Executive Summary
...

## Market & Industry Implications
...

## Key Takeaways for Investors
...

## Bottom Line
> ...
```

Supported syntax: headings, paragraphs, lists, bold/italic, links, images, blockquotes, horizontal rules, tables, code blocks.
The file name becomes the URL (`/posts/{file name}/`), so `date-slug.md` is recommended.

## Configuration (`config.json`)

| Key | Description |
| --- | --- |
| `site_title` / `site_tagline` | Name and subtitle shown in the header |
| `site_description` | Site description (search and social previews) |
| `base_url` | Public address. Change it when connecting a custom domain |
| `base_path` | Sub-path. The `global-free-magazine` repo uses `/global-free-magazine`; a custom domain uses `""` |
| `adsense_client` | `ca-pub-...` after AdSense approval (empty means no ads) |
| `adsense_slot_sidebar` / `adsense_slot_article` | Ad unit slot IDs (optional) |
| `ga4_measurement_id` | GA4 measurement ID (`G-...`). Empty means no Analytics tag |
| `contact_email` | Email shown on the contact and privacy pages |
| `categories` | Category names, slugs, and colors |

Once AdSense approves the site, filling in `adsense_client` generates the ad script and `ads.txt` automatically.
`ads.txt` takes a day or two to propagate; re-verify the site in Search Console / AdSense afterwards.

Filling in `ga4_measurement_id` puts the standard `gtag.js` snippet in the `<head>` of every page on the next build, so traffic needs no further change to the templates.

## Structure

```
config.json               site settings
posts/                    article sources (Markdown + frontmatter)
assets/                   CSS, default cover, favicon
scripts/build.py          static site generator using only the standard library
scripts/generate_post.py  Gemini + RSS auto-publish
scripts/fetch_markets.py  global and Korean market indicators (sparklines and long-range charts)
.github/workflows/        deploy.yml, auto-post.yml, update-markets.yml
```

## Local preview

```bash
python3 scripts/build.py
python3 -m http.server -d _site 8000
# http://localhost:8000/global-free-magazine/  ← served under the sub-path because of base_path
```

To preview at the root locally, temporarily set `base_path` in `config.json` to `""` and rebuild.

## Editorial principles

- We separate fact from interpretation and label unverified figures as estimates.
- We do not advise when to buy or sell any security. Every article is for information only.
- Advertising and partnerships are labeled and kept separate from editorial.
