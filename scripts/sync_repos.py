#!/usr/bin/env python3
"""Keep the repository list of the personal site in sync with GitHub.

Usage:
    python scripts/sync_repos.py            # rewrite the repo section of index.html
    python scripts/sync_repos.py --check    # exit 1 if index.html is out of date

Requires the GitHub CLI (`gh`) logged in, or GITHUB_TOKEN in the environment.

Only the marked block in index.html is rewritten, so the rest of the page can be
edited by hand:

    <!-- REPOS:START --> ... <!-- REPOS:END -->

Every public, non-fork repository of the owner is listed automatically. The
following rules only control how it is presented:

  * CATEGORY_RULES  - which filter group a repository belongs to
  * DESCRIPTIONS    - optional hand-written blurb (falls back to the GitHub description)
  * META            - optional short tech line shown at the bottom of the card
  * EXTRA_LINKS     - optional alternative link (a live demo, a model page, ...)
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

CATEGORY_ORDER = ["robotics", "vision", "tools"]
CATEGORY_LABELS = {"robotics": "Robotics", "vision": "Vision & AI", "tools": "Tools & Apps"}

# Rules deciding which filter group a repository belongs to (first match wins).
# Any repository that matches none of these lands in "tools".
CATEGORY_RULES: list[tuple[str, str]] = [
    ("robotics", r"ros|moveit|robot|turtlebot|uav|drone|simulation|perching|tracker|yopo|lingbot|vla|gamepad|terrain|piano|gesture"),
    ("vision", r"vision|vllm|inference|llm|kv-cache|quant|qwen|comfyui|hunyuan|depth|mvs"),
]
# Repositories that a keyword rule would mis-file.
CATEGORY_OVERRIDES: dict[str, str] = {
    "HyperFidel": "tools",
}

# Optional hand-written blurbs, keyed by repository name. Repositories missing
# here fall back to the GitHub description.
DESCRIPTIONS: dict[str, str] = {
    "turtlebot4-nav-rrt-star-apf": "TurtleBot4 (ROS 2 Humble) navigation stack: RRT* global planning, Stanley path following and APF dynamic obstacle avoidance, with reports and rosbag data.",
    "robotics-practice-labs": "ZJU Robotics I intensive training: SolidWorks/URDF modeling, kinematics and trajectory planning in CoppeliaSim, and real desktop-arm pick-and-place.",
    "gamepad-input-recorder": "Read-only, high-frequency Xbox controller input recorder for research: up to 1000 Hz, microsecond timestamps, and a live SSE dashboard.",
    "comfyui-image-studio": "Minimal Chinese web UI for local ComfyUI image generation (Krea 2, Z-Image, MOSS), tuned for 8 GB consumer GPUs and reachable from your phone.",
    "ember-protocol": "A UE 5.8 mech arena showcasing an AI-generated asset pipeline: image model → Blender → Hunyuan3D meshes and PBR textures → Unreal Engine.",
    "ai-nav": "DevAI Hub — a lightweight AI tools and developer navigation workbench in React 19, with in-site search, favorites and offline utilities.",
    "opencode-blender-bridge": "OpenCode plugin that drives a live Blender session: viewport frames, Python kernel, headless workers, jobs, snapshots, render/export and parametric CAD.",
    "HyperFidel": "A local-first Hi-Fi music player and library for Windows, Linux and macOS: bit-perfect WASAPI/ASIO/ALSA output, native DSD, gapless playback and an MCP server.",
    "flclash-ios": "An iOS port of FlClash (derived from concord-net/FlClash, GPL-3.0): full Flutter UI with a Rust Concord core and NetworkExtension packet tunnel.",
    "inference-research": "KV-cache quantization and eviction experiments for LLM inference on a single 8 GB GPU: reproducible benchmarks, FP8 calibration diagnostics, and an honest failure analysis.",
    "qwen4-local-deployment": "Running Qwen4-35B-A3B locally on an 8 GB laptop (Windows + Ubuntu): experts 100% resident in VRAM + RAM, 512K context, ~100 tok/s decode, with full debugging notes.",
    "cantonese-mac-app": "YueXue YueAi — an offline-first macOS Cantonese learning app with a custom Jyutping engine, neural pronunciation, illustrated scenarios, and an optional AI study companion.",
}

# Short tech line shown at the bottom-left of each card.
META: dict[str, str] = {
    "turtlebot4-nav-rrt-star-apf": "ROS 2 · TurtleBot4",
    "robotics-practice-labs": "URDF · Kinematics",
    "gamepad-input-recorder": "Windows · XInput",
    "comfyui-image-studio": "ComfyUI · 8 GB",
    "ember-protocol": "UE 5.8 · Hunyuan3D",
    "ai-nav": "React · Vite",
    "opencode-blender-bridge": "Blender · OpenCode",
    "HyperFidel": "Apache-2.0 · Audio",
    "flclash-ios": "iOS · GPL-3.0",
    "inference-research": "vLLM · KV-cache",
    "qwen4-local-deployment": "8 GB GPU · 512K ctx",
    "cantonese-mac-app": "SwiftUI · macOS",
}

# Optional alternative link: repo -> (url, label).
EXTRA_LINKS: dict[str, tuple[str, str]] = {
    "ai-nav": ("https://ai-nav-wuuwuu26.vercel.app", "Live app"),
}

# Set to True to list only the repositories in CURATED_LIST. Leave False to
# auto-list every public, non-fork repository.
CURATED = True
CURATED_LIST = [
    "turtlebot4-nav-rrt-star-apf", "robotics-practice-labs", "gamepad-input-recorder",
    "qwen4-local-deployment", "inference-research", "ember-protocol", "comfyui-image-studio",
    "cantonese-mac-app", "opencode-blender-bridge", "flclash-ios", "HyperFidel", "ai-nav",
]

# Repositories that are private (or otherwise not returned by the public API), so
# they have to be described by hand. Fields mirror the GitHub repo JSON.
MANUAL_REPOS: dict[str, dict] = {
    "inference-research": {
        "name": "inference-research",
        "html_url": "https://github.com/wuuwuu26/inference-research",
        "description": "",
        "language": "Python",
        "pushed_at": "2026-12-24T05:46:22Z",
    },
}

# Repositories that are not projects (the site itself) are skipped.
EXCLUDE = {"wuuwuu26.github.io"}

LANG_COLORS = {
    "Python": "#3572A5", "HTML": "#e34c26", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
    "C++": "#f34b7d", "C": "#555555", "Rust": "#dea584", "C#": "#178600", "Go": "#00ADD8",
    "Java": "#b07219", "Shell": "#89e051", "Swift": "#F05138", "Dart": "#00B4AB",
    "CSS": "#563d7c", "Jupyter Notebook": "#DA5B0B",
}


def gh_api(path: str) -> object:
    cmd = ["gh", "api", path]
    if os.environ.get("GITHUB_TOKEN"):
        cmd[2:2] = ["-H", f"Authorization: Bearer {os.environ['GITHUB_TOKEN']}"]
    return json.loads(subprocess.run(cmd, capture_output=True, check=True).stdout)


def list_repos() -> list[dict]:
    repos = gh_api(f"users/{OWNER}/repos?per_page=100&type=owner")
    return [r for r in repos if not r.get("fork") and not r.get("archived") and r["name"] not in EXCLUDE]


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
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_repo(repo: dict, cat: str) -> str:
    name = repo["name"]
    text = esc(DESCRIPTIONS.get(name) or repo.get("description") or "") or "No description yet."
    language = repo.get("language") or "Repo"
    color = LANG_COLORS.get(language, "#58b8f5")
    meta = META.get(name) or f"{language} · {CATEGORY_LABELS[cat]}"
    url = esc(repo["html_url"])
    extra = EXTRA_LINKS.get(name)
    if extra:
        go = f'<a class="go" href="{esc(extra[0])}" target="_blank" rel="noopener"><span>{esc(extra[1])}</span>{EXT_ICON}</a>'
    else:
        go = f'<a class="go" href="{url}" target="_blank" rel="noopener"><span>Repo</span>{EXT_ICON}</a>'
    return (
        f'      <article class="repo" data-cat="{cat}">\n'
        f'        <div class="repo-top"><h4><a href="{url}" target="_blank" rel="noopener">{esc(name)}</a></h4>'
        f'<span class="lang"><span class="dot" style="background:{color}"></span>{esc(language)}</span></div>\n'
        f'        <p>{text}</p>\n'
        f'        <div class="repo-meta"><span>{esc(meta)}</span>{go}</div>\n'
        f'      </article>'
    )

EXT_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M9 7h8v8"/></svg>'
)


def build() -> tuple[str, dict[str, int]]:
    repos = list_repos()
    have = {r["name"] for r in repos}
    for name, manual in MANUAL_REPOS.items():
        if name not in have:
            repos.append(dict(manual))
    if CURATED:
        wanted = set(CURATED_LIST)
        repos = [r for r in repos if r["name"] in wanted]
    grouped: dict[str, list[dict]] = {c: [] for c in CATEGORY_ORDER}
    for r in repos:
        grouped[category_of(r)].append(r)
    for c in grouped:
        grouped[c].sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    cards: list[str] = []
    counts: dict[str, int] = {}
    for c in CATEGORY_ORDER:
        for r in grouped[c]:
            cards.append(render_repo(r, c))
        counts[c] = len(grouped[c])
    return "\n".join(cards), counts


def update(check: bool) -> int:
    html = INDEX.read_text(encoding="utf-8")
    block, counts = build()
    new = html
    pattern = r"<!-- REPOS:START -->.*?<!-- REPOS:END -->"
    if not re.search(pattern, new, flags=re.S):
        print("marker REPOS:START/REPOS:END not found in index.html", file=sys.stderr)
        return 1
    new = re.sub(pattern, lambda _: f"<!-- REPOS:START -->\n{block}\n      <!-- REPOS:END -->", new, flags=re.S)
    if check:
        if new != html:
            print("index.html is out of date — run scripts/sync_repos.py", file=sys.stderr)
            return 1
        print("index.html is up to date")
        return 0
    INDEX.write_text(new, encoding="utf-8", newline="\n")
    total = sum(counts.values())
    print(f"updated {total} repositories in {INDEX.name}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html is out of date")
    args = ap.parse_args()
    raise SystemExit(update(args.check))
