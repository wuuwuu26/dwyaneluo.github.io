#!/usr/bin/env python3
"""Keep the repository list of the personal site in sync with GitHub.

Usage:
    python scripts/sync_repos.py            # rewrite the repo sections of index.html
    python scripts/sync_repos.py --check    # exit 1 if index.html is out of date

Requires the GitHub CLI (`gh`) logged in, or GITHUB_TOKEN in the environment.

Only the two marked blocks in index.html are rewritten, so the rest of the page
can be edited by hand:

    <!-- REPOS:START --> ... <!-- REPOS:END -->               (English / default)
    <!-- REPOS:ZH:START --> ... <!-- REPOS:ZH:END -->          (Chinese, swapped in by JS)

Repositories are discovered from the owner's public, non-fork repos. To show one
in the grid, add it to CATEGORIES below (category + display order). To give it a
nicer bilingual blurb, add it to DESCRIPTIONS.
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
CATEGORIES: dict[str, tuple[str, int]] = {
    "turtlebot4-nav-rrt-star-apf": ("robotics", 1),
    "robotics-practice-labs": ("robotics", 2),
    "gamepad-input-recorder": ("robotics", 3),
    "comfyui-image-studio": ("vision", 1),
    "ember-protocol": ("vision", 2),
    "ai-nav": ("vision", 3),
    "opencode-blender-bridge": ("tools", 1),
    "HyperFidel": ("tools", 2),
    "flclash-ios": ("tools", 3),
}

# Hand-written bilingual blurbs, keyed by repository name. Repos missing here
# fall back to the GitHub description.
DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "turtlebot4-nav-rrt-star-apf": (
        "TurtleBot4 (ROS 2 Humble) navigation stack: RRT* global planning, Stanley path following and APF dynamic obstacle avoidance, with reports and rosbag data.",
        "TurtleBot4（ROS 2 Humble）导航栈：RRT* 全局规划、Stanley 路径跟踪与 APF 动态避障，附实验报告与 rosbag 数据。",
    ),
    "robotics-practice-labs": (
        "ZJU Robotics I intensive training: SolidWorks/URDF modeling, kinematics and trajectory planning in CoppeliaSim, and real desktop-arm pick-and-place.",
        "浙大机器人强化训练：SolidWorks/URDF 建模、CoppeliaSim 运动学与轨迹规划，以及真实桌面机械臂抓取放置。",
    ),
    "gamepad-input-recorder": (
        "Read-only, high-frequency Xbox controller input recorder for research: up to 1000 Hz, microsecond timestamps, and a live SSE dashboard.",
        "面向研究的只读高频 Xbox 手柄输入记录器：最高 1000 Hz、微秒级时间戳，并带实时 SSE 仪表盘。",
    ),
    "comfyui-image-studio": (
        "Minimal Chinese web UI for local ComfyUI image generation (Krea 2, Z-Image, MOSS), tuned for 8 GB consumer GPUs and reachable from your phone.",
        "本地 ComfyUI 图像生成的简洁中文 Web 界面（Krea 2、Z-Image、MOSS），针对 8 GB 消费级显卡调优，手机同网可用。",
    ),
    "ember-protocol": (
        "A UE 5.8 mech arena showcasing an AI-generated asset pipeline: image model → Blender → Hunyuan3D meshes and PBR textures → Unreal Engine.",
        "UE 5.8 机甲竞技场，展示 AI 生成资产流水线：图像模型 → Blender → Hunyuan3D 模型与 PBR 贴图 → Unreal Engine。",
    ),
    "ai-nav": (
        "DevAI Hub — a lightweight AI tools and developer navigation workbench in React 19, with in-site search, favorites and offline utilities.",
        "DevAI Hub：基于 React 19 的轻量 AI 工具与开发者导航工作台，支持站内搜索、本地收藏与离线小工具。",
    ),
    "opencode-blender-bridge": (
        "OpenCode plugin that drives a live Blender session: viewport frames, Python kernel, headless workers, jobs, snapshots, render/export and parametric CAD.",
        "驱动实时 Blender 会话的 OpenCode 插件：视口帧、Python 内核、无头任务、快照、渲染/导出与参数化 CAD。",
    ),
    "HyperFidel": (
        "A local-first Hi-Fi music player and library for Windows, Linux and macOS: bit-perfect WASAPI/ASIO/ALSA output, native DSD, gapless playback and an MCP server.",
        "面向 Windows / Linux / macOS 的本地 Hi-Fi 音乐播放器与曲库：WASAPI/ASIO/ALSA 比特完美输出、原生 DSD、无缝播放与 MCP 服务。",
    ),
    "flclash-ios": (
        "An iOS port of FlClash (derived from concord-net/FlClash, GPL-3.0): full Flutter UI with a Rust Concord core and NetworkExtension packet tunnel.",
        "FlClash 的 iOS 移植版（衍生自 concord-net/FlClash，GPL-3.0）：完整 Flutter 界面、Rust Concord 内核与 NetworkExtension 隧道。",
    ),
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
}

# Optional alternative link: repo -> (url, en label, zh label).
EXTRA_LINKS: dict[str, tuple[str, str, str]] = {
    "ai-nav": ("https://ai-nav-wuuwuu26.vercel.app", "Live app", "在线应用"),
}

LANG_COLORS = {
    "Python": "#3572A5", "HTML": "#e34c26", "TypeScript": "#3178c6", "JavaScript": "#f1e05a",
    "C++": "#f34b7d", "C": "#555555", "Rust": "#dea584", "C#": "#178600", "Go": "#00ADD8",
    "Java": "#b07219", "Shell": "#89e051", "Swift": "#F05138", "Dart": "#00B4AB",
    "CSS": "#563d7c", "Jupyter Notebook": "#DA5B0B",
}
CATEGORY_LABELS = {"robotics": "Robotics", "vision": "Vision & AI", "tools": "Tools & Apps"}

EXT_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
    'stroke-linecap="round" stroke-linejoin="round"><path d="M7 17 17 7M9 7h8v8"/></svg>'
)


def gh_api(path: str) -> object:
    cmd = ["gh", "api", path]
    if os.environ.get("GITHUB_TOKEN"):
        cmd[2:2] = ["-H", f"Authorization: Bearer {os.environ['GITHUB_TOKEN']}"]
    return json.loads(subprocess.run(cmd, capture_output=True, check=True).stdout)


def list_repos() -> list[dict]:
    repos = gh_api(f"users/{OWNER}/repos?per_page=100&type=owner")
    return [r for r in repos if not r.get("fork") and not r.get("archived")]


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_repo(repo: dict, lang: str) -> str:
    name = repo["name"]
    cat, _ = CATEGORIES[name]
    desc = DESCRIPTIONS.get(name)
    if desc:
        text = desc[1] if lang == "zh" else desc[0]
    else:
        text = esc(repo.get("description") or "")
        if not text:
            text = "暂无简介。" if lang == "zh" else "No description yet."
    language = repo.get("language") or "Repo"
    color = LANG_COLORS.get(language, "#58b8f5")
    meta = META.get(name) or f"{language} · {CATEGORY_LABELS[cat]}"
    url = esc(repo["html_url"])
    extra = EXTRA_LINKS.get(name)
    if extra:
        go = (
            f'<a class="go" href="{esc(extra[0])}" target="_blank" rel="noopener">'
            f'<span data-l="en">{esc(extra[1])}</span><span data-l="zh">{esc(extra[2])}</span>{EXT_ICON}</a>'
        )
    else:
        go = (
            f'<a class="go" href="{url}" target="_blank" rel="noopener">'
            f'<span data-l="en">Repo</span><span data-l="zh">仓库</span>{EXT_ICON}</a>'
        )
    return (
        f'      <article class="repo" data-cat="{cat}">\n'
        f'        <div class="repo-top"><h4><a href="{url}" target="_blank" rel="noopener">{esc(name)}</a></h4>'
        f'<span class="lang"><span class="dot" style="background:{color}"></span>{esc(language)}</span></div>\n'
        f'        <p data-l="en">{text if lang == "en" else ""}</p>\n'
        f'        <p data-l="zh">{text if lang == "zh" else ""}</p>\n'
        f'        <div class="repo-meta"><span>{esc(meta)}</span>{go}</div>\n'
        f'      </article>'
    )


def build() -> tuple[str, str, int]:
    repos = list_repos()
    by_name = {r["name"]: r for r in repos}
    missing = [n for n in CATEGORIES if n not in by_name]
    if missing:
        print("warning: in CATEGORIES but not on GitHub: " + ", ".join(missing), file=sys.stderr)
    ordered = sorted(
        (by_name[n] for n in CATEGORIES if n in by_name),
        key=lambda r: (CATEGORY_ORDER.index(CATEGORIES[r["name"]][0]), CATEGORIES[r["name"]][1]),
    )
    return (
        "\n".join(render_repo(r, "en") for r in ordered),
        "\n".join(render_repo(r, "zh") for r in ordered),
        len(ordered),
    )


def update(check: bool) -> int:
    html = INDEX.read_text(encoding="utf-8")
    en, zh, count = build()
    new = html
    for start, end, block in (("REPOS:START", "REPOS:END", en), ("REPOS:ZH:START", "REPOS:ZH:END", zh)):
        pattern = rf"<!-- {start} -->.*?<!-- {end} -->"
        if not re.search(pattern, new, flags=re.S):
            print(f"marker {start}/{end} not found in index.html", file=sys.stderr)
            return 1
        new = re.sub(pattern, lambda _: f"<!-- {start} -->\n{block}\n      <!-- {end} -->", new, flags=re.S)
    if check:
        if new != html:
            print("index.html is out of date — run scripts/sync_repos.py", file=sys.stderr)
            return 1
        print("index.html is up to date")
        return 0
    INDEX.write_text(new, encoding="utf-8", newline="\n")
    print(f"updated {count} repositories in {INDEX.name}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="exit 1 if index.html is out of date")
    args = ap.parse_args()
    raise SystemExit(update(args.check))
