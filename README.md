# Dwyane Luo — personal website

Source for https://wuuwuu26.github.io — academic homepage of Dwyane Luo (Zhejiang University, robotics / computer vision / embodied AI). English only, single static page.

> Published at <https://wuuwuu26.github.io/> from `wuuwuu26/wuuwuu26.github.io`.

## Layout

Left sidebar (sticky on desktop, stacked on mobile) with photo, name, navigation and links; right column with **About → Selected work → All repositories → Skills → Contact**.

## Structure

```
index.html                   the whole site (single static HTML file, clean single stylesheet)
assets/                      avatar + project thumbnails (WebP) and thumb-qwen4.svg
scripts/sync_repos.py        regenerates the repository table rows from the GitHub API
.github/workflows/pages.yml  deploys to GitHub Pages on push to main
.nojekyll                    serves files as-is
preview.py                   local preview server (http://127.0.0.1:8000)
```

## Editing

- **About, selected work, skills** — edit `index.html` directly.
- **Repository table** — rows between `<!-- REPOS:START -->` and `<!-- REPOS:END -->` are generated. Run:
  ```bash
  python scripts/sync_repos.py          # update index.html
  python scripts/sync_repos.py --check  # check without writing
  ```
  Repositories are rendered as plain `<tr>` elements in the HTML, so the links work without JavaScript. The inline script only adds keyword search and the category filter on top.

### Configuration in `scripts/sync_repos.py`

- `DESCRIPTIONS` — nicer blurbs for specific repositories (falls back to the GitHub description).
- `CATEGORY_OVERRIDES` / `CATEGORY_RULES` — group repositories into Robotics / Vision / AI / Software / Tools. Categories and filter buttons are generated from `CATEGORY_LABELS` in `CATEGORY_LABELS` order.
- `EXTRA_LINKS` — make a repository name open a live demo instead of its GitHub page.
- `SHOW_PRIVATE_REPOS` — leave `False` so visitors never click links to private repositories (they would get a 404). If you set it to `True`, also list the private repo in `MANUAL_REPOS`.
- `EXCLUDE` — repository names to skip (the site repo itself is excluded).
