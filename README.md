# Dwyane Luo — personal website

Source for the bilingual (English / 中文) academic homepage of Dwyane Luo — robotics, computer vision and embodied AI.

> The site is published at <https://wuuwuu26.github.io/dwyaneluo.github.io/>.
> It is hosted from a project repository; a `<user>.github.io` address needs a repo with that exact name under that account.

## Structure

```
index.html                 the whole site (single file, no build step)
assets/                    hero banner + project screenshots (WebP)
scripts/sync_repos.py      regenerates the repository cards from the GitHub API
.github/workflows/pages.yml deploys the repo to GitHub Pages on every push to main
.nojekyll                  tells Pages to serve files as-is
```

## Editing content

- **Text, layout, colours** — edit `index.html`. Every translatable element carries `data-l="en"` / `data-l="zh"`; the `EN / 中文` switch toggles `data-lang` on `<html>` and remembers the choice in `localStorage`.
- **Featured project cards** — six hand-written cards live between `<!-- 1 MindCloud -->` and the closing of `.cards` in `index.html`.
- **Repository grid (9 repos)** — generated. Between `REPOS:START` / `REPOS:END` (English) and `REPOS:ZH:START` / `REPOS:ZH:END` (Chinese, inside `<template id="zhRepos">`). Don't edit by hand; run the script instead.

## Refreshing repositories from GitHub

```bash
python scripts/sync_repos.py          # rewrites the two generated blocks in index.html
python scripts/sync_repos.py --check  # exit 1 if index.html is out of date
```

Requires the GitHub CLI (`gh auth login`) or `GITHUB_TOKEN`. The script reads the public repos of `wuuwuu26`; to add a newly created repo to the grid, add it to `CATEGORIES` (and optionally `DESCRIPTIONS` / `META`) at the top of `scripts/sync_repos.py`, then re-run.

## Local preview

```bash
python preview.py            # serves http://127.0.0.1:8000/
# or: python -m http.server 8000
```

## Custom domain

To use a custom domain instead of `dwyaneluo.github.io`, add a `CNAME` file containing the domain at the repo root and point a DNS `CNAME` record to `dwyaneluo.github.io` (or A records to GitHub Pages' IPs).
