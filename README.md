# Dwyane Luo — personal website

Source for https://wuuwuu26.github.io — the academic homepage of Dwyane Luo (robotics, computer vision and embodied AI). English only, single static page.

> Published at <https://wuuwuu26.github.io/> from the repository `wuuwuu26/wuuwuu26.github.io`.

## Structure

```
index.html                 the whole site (single file, no build step)
assets/                    hero banner + project screenshots (WebP)
scripts/sync_repos.py      regenerates the repository cards from the GitHub API
.github/workflows/pages.yml deploys the repo to GitHub Pages on every push to main
.nojekyll                  tells Pages to serve files as-is
```

## Editing content

- **Text, layout, colours** — edit `index.html` directly; it is plain English HTML with no language switching.
- **Featured project cards** — six hand-written cards live between `<!-- 1 MindCloud -->` and the closing of `.cards` in `index.html`.
- **Repository grid** — generated between `REPOS:START` / `REPOS:END` from the GitHub API. Don't edit by hand; run the script instead.

## Refreshing repositories from GitHub

```bash
python scripts/sync_repos.py          # rewrites the generated repository block in index.html
python scripts/sync_repos.py --check  # exit 1 if index.html is out of date
```

Requires the GitHub CLI (`gh auth login`) or `GITHUB_TOKEN`. The script reads the public repos of `wuuwuu26`. By default `CURATED = True`, so only the repos listed in `CURATED_LIST` are shown; set it to `False` (or add the name to the list) to include newer repositories, then re-run. Category rules, descriptions and extra links live at the top of the same script.

## Local preview

```bash
python preview.py            # serves http://127.0.0.1:8000/
# or: python -m http.server 8000
```

## Custom domain

To use a custom domain instead of `dwyaneluo.github.io`, add a `CNAME` file containing the domain at the repo root and point a DNS `CNAME` record to `dwyaneluo.github.io` (or A records to GitHub Pages' IPs).
