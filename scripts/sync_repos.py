#!/usr/bin/env python3
"""Sync the repository table on the personal site with GitHub.

Usage:
    python scripts/sync_repos.py            # rewrite the repository rows in index.html
    python scripts/sync_repos.py --check    # exit 1 if index.html is out of date

Requires the GitHub CLI (`gh`) logged in, or GITHUB_TOKEN in the environment.

Only the rows between REPOS:START and REPOS:END inside <tbody id="repoRows"> are
rewritten. Each repository becomes a static <tr> in the HTML, so the links are
visible without JavaScript; the page's small script only filters those rows.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OWNER = "wuuwuu26"

# Repositories that are not projects of their own (the site itself).
EXCLUDE = {"wuuwuu26.github.io"}

# Set True to also show private repositories that you describe in MANUAL_REPOS.
# Leave False so visitors never click a link that 404s for them.
SHOW_PRIVATE_REPOS = False

MANUAL_REPOS: dict[str, dict] = {
    "inference-research": {
        "name": "inference-research",
        "html_url": "https://github.com/wuuwuu26/inference-research",
        "description": "",
        "language": "Python",
        "topics": ["vllm", "kv-cache", "llm-inference"],
    },
}

CATEGORY_LABELS = {"robotics": "Robotics", "vision": "AI & Vision", "tools": "Tools"}

# Rules deciding which filter group a repository belongs to (first match wins).
CATEGORY_RULES: list[tuple[str, str]] = [
    ("robotics", r"ros|moveit|robot|turtlebot|uav|drone|simulation|perching|tracker|yopo|lingbot|vla|gamepad|terrain|piano|gesture"),
    ("vision", r"vision|vllm|inference|llm|kv-cache|quant|qwen|comfyui|hunyuan|depth|mvs|vla"),
]
CATEGORY_OVERRIDES: dict[str, str] = {
    "HyperFidel": "tools",
}

# Optional nicer descriptions (English). Repositories missing here use their
# GitHub description.
DESCRIPTIONS: dict[str, str] = {
    "turtlebot4-nav-rrt-star-apf": "TurtleBot4 (ROS 2 Humble) navigation: RRT* global planning, Stanley path following and APF obstacle avoidance.",
    "robotics-practice-labs": "ZJU Robotics I training: URDF modeling, kinematics and trajectory planning in CoppeliaSim, and real-arm pick-and-place.",
    "gamepad-input-recorder": "Read-only Xbox controller recorder for research: up to 1000 Hz, microsecond timestamps and a live web dashboard.",
    "comfyui-image-studio": "Minimal Chinese web UI for local ComfyUI image generation, tuned for 8 GB GPUs.",
    "ember-protocol": "UE 5.8 mech arena driven by an AI asset pipeline: ComfyUI, Blender and Hunyuan3D meshes with PBR textures.",
    "ai-nav": "DevAI Hub — a lightweight AI tools and developer navigation workbench in React 19.",
    "opencode-blender-bridge": "OpenCode plugin that drives a live Blender session: viewport frames, Python kernel, headless workers and parametric CAD.",
    "HyperFidel": "Local-first Hi-Fi music player for Windows, Linux and macOS: WASAPI/ASIO/ALSA bit-perfect output and native DSD.",
    "flclash-ios": "iOS port of FlClash with a Rust Concord core and NetworkExtension packet tunnel (GPL-3.0).",
    "qwen4-local-deployment": "Running Qwen4-35B-A3B locally on an 8 GB laptop: experts resident in VRAM + RAM, 512K context, ~100 tok/s decode.",
    "inference-research": "KV-cache quantization and eviction on Qwen2.5-7B with vLLM: INT8 per-token-head PPL 7.91 vs 7.82 fp16, 1.94× KV capacity, and FP8 scale-calibration analysis.",
}

# Optional live-demo / model link used as the main click target of the name.
EXTRA_LINKS: dict[str, tuple[str, str]] = {
    "ai-nav": ("https://ai-nav-wuuwuu26.vercel.app", "Live app"),
}


def gh_api(path: str) -> object:
    cmd = ["gh", "api", path]
    if os.environ.get("GITHUB_TOKEN"):
        cmd[2:2] = ["-H", f"Authorization: Bearer {os.environ['GITHUB_TOKEN']}"]
    p = subprocess.run(cmd, capture_output=True, check=True)
    return json.loads(p.stdout.decode("utf-8"))


def list_repos() -> list[dict]:
    repos = gh_api(f"users/{OWNER}/repos?per_page=100&type=owner")
    return [
        r for r in repos
        if not r.get("fork") and not r.get("archived") and r["name"] not in EXCLUDE
        and (not r.get("private") or SHOW_PRIVATE_REPOS)
    ]


def category_of(repo: dict) -> str:
    name = repo["name"]
    if name in CATEGORY_OVERRIDES:
        return CATEGORY_OVERRIDES[name]
    hay = " ".join([name.lower(), (repo.get("description") or "").lower()] + (repo.get("topics") or []))
    for cat, pattern in CATEGORY_RULES:
        if re.search(pattern, hay):
            return cat
    return "tools"


def esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_row(repo: dict) -> str:
    name = repo["name"]
    cat = category_of(repo)
    text = DESCRIPTIONS.get(name) or repo.get("description") or ""
    lang = repo.get("language") or ""
    url = repo["html_url"]
    extra = EXTRA_LINKS.get(name)
    href = extra[0] if extra else url
    lang_html = f'<span class="repo-lang">{esc(lang)}</span><br>' if lang else ""
    desc_html = f'<span class="repo-desc">{esc(text)}</span>' if text else ""
    return (
        f'          <tr data-cat="{cat}"><td><a class="repo-name" href="{esc(href)}" target="_blank" rel="noopener">{esc(name)}</a>'
        f'{desc_html}</td>'
        f'<td>{lang_html}<a href="{esc(url)}" target="_blank" rel="noopener" style="font-size:12.5px">Repo ↗</a></td></tr>'
    )


def build() -> tuple[str, dict[str, int]]:
    repos = list_repos()
    have = {r["name"] for r in repos}
    if SHOW_PRIVATE_REPOS:
        for name, manual in MANUAL_REPOS.items():
            if name not in have:
                repos.append(dict(manual))
    for r in repos:
        r["_cat"] = category_of(r)
    order = {"robotics": 0, "vision": 1, "tools": 2}
    repos.sort(key=lambda r: (order.get(r["_cat"], 3), r["name"].lower()))
    rows = [render_row(r) for r in repos]
    counts = {"all": len(repos)}
    for c in CATEGORY_LABELS:
        counts[c] = sum(1 for r in repos if r["_cat"] == c)
    return "\n".join(rows), counts


def update(check: bool) -> int:
    html = INDEX.read_text(encoding="utf-8")
    rows, counts = build()
    pattern = r"(<!-- REPOS:START -->).*?(<!-- REPOS:END -->)"
    if not re.search(pattern, html, flags=re.S):
        print("marker REPOS:START/REPOS:END not found in index.html", file=sys.stderr)
        return 1
    new = re.sub(pattern, lambda _: f"<!-- REPOS:START -->\n{rows}\n          <!-- REPOS:END -->", html, flags=re.S)
    # keep the initial count text accurate before JS runs
    new = re.sub(r'(<p class="repo-count" id="repoCount">)[^<]*', rf'\g<1>{counts["all"]} repositories', new)
    if check:
        if new != html:
            print("index.html is out of date — run scripts/sync_repos.py", file=sys.stderr)
            return 1
        print("index.html is up to date")
        return 0
    INDEX.write_text(new, encoding="utf-8", newline="\n")
    print(f"updated {counts['all']} repositories in {INDEX.name} (robotics={counts['robotics']}, vision={counts['vision']}, tools={counts['tools']})")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html is out of date")
    args = ap.parse_args()
    raise SystemExit(update(args.check))
