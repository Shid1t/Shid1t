#!/usr/bin/env python3
"""Regenerate assets/github-telemetry.svg from live GitHub public repo data.

Uses only the Python standard library so it runs anywhere with zero installs.
"""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "Shid1t")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT = Path(__file__).resolve().parent.parent / "assets" / "github-telemetry.svg"

COLOR_MAP = {
    "Vue": ("#41b883", "#6ee7b7"),
    "Python": ("#3b82f6", "#93c5fd"),
    "TypeScript": ("#00d8ff", "#7dd3fc"),
    "JavaScript": ("#facc15", "#fef08a"),
    "CSS": ("#a855f7", "#d8b4fe"),
    "HTML": ("#f97316", "#fdba74"),
    "Rust": ("#fb923c", "#fed7aa"),
}
FALLBACK_COLORS = ("#ff2e97", "#f9a8d4")


def gh_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-telemetry",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_stats() -> dict:
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")

    public_total = len(repos)
    original_repos = [r for r in repos if not r.get("fork")]
    fork_count = public_total - len(original_repos)
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)

    lang_bytes: dict[str, int] = {}
    for repo in original_repos:
        if repo.get("languages_url"):
            data = gh_get(repo["languages_url"])
            for lang, size in data.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(size)

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)

    top4 = sorted_langs[:4]
    other_bytes = sum(v for _, v in sorted_langs[4:])
    segments = [(name, size / total_bytes) for name, size in top4]
    if other_bytes > 0:
        segments.append(("Other", other_bytes / total_bytes))

    created = user.get("created_at", "2020-06-29T00:00:00Z")
    member_since = f"{created[:4]}.{created[5:7]}"

    return {
        "member_since": member_since,
        "public_total": public_total,
        "original_count": len(original_repos),
        "fork_count": fork_count,
        "total_stars": total_stars,
        "segments": segments,
    }


def render_svg(stats: dict) -> str:
    bar_x = 34
    bar_w = 1132
    x_cursor = float(bar_x)
    rects = []
    legends = []
    legend_x = 0

    for idx, (lang, ratio) in enumerate(stats["segments"]):
        seg_w = round(bar_w * ratio) if idx < len(stats["segments"]) - 1 else round(bar_x + bar_w - x_cursor)
        seg_w = max(seg_w, 4)
        fill, label_fill = COLOR_MAP.get(lang, FALLBACK_COLORS)
        rects.append(f'    <rect x="{round(x_cursor)}" y="148" width="{seg_w}" height="18" fill="{fill}"/>')
        x_cursor += seg_w

        pct = f"{ratio * 100:.1f}%"
        display_name = "Other" if lang == "Other" else lang
        legends.append(
            f'    <circle cx="{legend_x + 7}" cy="-4" r="5" fill="{fill}"/>\n'
            f'    <text x="{legend_x + 19}" y="0" fill="#e2e8f0">{display_name} <tspan fill="{label_fill}">{pct}</tspan></text>'
        )
        legend_x += 28 + len(f"{display_name} {pct}") * 9.5 + 32

    top_two = [name for name, _ in stats["segments"][:2]]
    core_duo = f"{top_two[0][:3]} × {top_two[1][:2]}" if len(top_two) >= 2 else (top_two[0] if top_two else "Code")

    tile4_label = "TOTAL STARS" if stats["total_stars"] > 0 else "CURRENT MODE"
    tile4_value = f"{stats['total_stars']:02d}" if stats["total_stars"] > 0 else "AI BUILD"
    tile4_sub = "感谢每一颗 ★" if stats["total_stars"] > 0 else "MCP / 工具链"

    rects_xml = "\n".join(rects)
    legends_xml = "\n\n".join(legends)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="224" viewBox="0 0 1200 224" role="img" aria-label="{USERNAME} GitHub Telemetry and Language DNA">
  <defs>
    <linearGradient id="telBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070b16"/>
      <stop offset="55%" stop-color="#0d1122"/>
      <stop offset="100%" stop-color="#140b24"/>
    </linearGradient>
    <linearGradient id="telBorder" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.72"/>
      <stop offset="50%" stop-color="#a855f7" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#ff2e97" stop-opacity="0.72"/>
    </linearGradient>
    <linearGradient id="shimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="dnaClip">
      <rect x="34" y="148" width="1132" height="18" rx="9"/>
    </clipPath>
    <style><![CDATA[
      .mono {{ font-family: 'JetBrains Mono', 'Fira Code', 'SF Mono', Consolas, monospace; }}
      .sans {{ font-family: 'PingFang SC', 'Microsoft YaHei', 'SF Pro Display', 'Segoe UI', system-ui, sans-serif; }}
      .sweep {{ animation: dnaSweep 4.5s ease-in-out infinite; }}
      @keyframes dnaSweep {{
        0% {{ transform: translateX(-220px); }}
        100% {{ transform: translateX(1200px); }}
      }}
      .glowPulse {{ animation: gp 2.6s ease-in-out infinite; }}
      @keyframes gp {{
        0%, 100% {{ opacity: 0.75; }}
        50% {{ opacity: 1; }}
      }}
    ]]></style>
  </defs>

  <rect x="1.5" y="1.5" width="1197" height="221" rx="18" fill="url(#telBg)" stroke="url(#telBorder)" stroke-width="1.6"/>

  <text class="mono" x="34" y="34" font-size="12" font-weight="700" fill="#00f0ff" letter-spacing="2">◈ DEVELOPER TELEMETRY // ORIGINAL REPOS</text>
  <text class="mono" x="1166" y="34" text-anchor="end" font-size="11.5" fill="#94a3b8">AUTO-SYNC · @{USERNAME}</text>
  <line x1="34" y1="46" x2="1166" y2="46" stroke="#1e293b" stroke-width="1"/>

  <g transform="translate(34, 62)">
    <rect x="0" y="0" width="265" height="62" rx="12" fill="#0b152a" stroke="#00f0ff" stroke-opacity="0.32"/>
    <text class="mono" x="18" y="24" font-size="10.5" fill="#7dd3fc" letter-spacing="1.2">MEMBER SINCE</text>
    <text class="mono glowPulse" x="18" y="49" font-size="23" font-weight="800" fill="#00f0ff">{stats["member_since"]}</text>
    <text class="sans" x="247" y="48" text-anchor="end" font-size="12" fill="#64748b">持续探索中</text>

    <rect x="289" y="0" width="265" height="62" rx="12" fill="#13112b" stroke="#a855f7" stroke-opacity="0.38"/>
    <text class="mono" x="307" y="24" font-size="10.5" fill="#d8b4fe" letter-spacing="1.2">PUBLIC REPOS</text>
    <text class="mono glowPulse" x="307" y="49" font-size="23" font-weight="800" fill="#c084fc">{stats["public_total"]:02d}</text>
    <text class="sans" x="536" y="48" text-anchor="end" font-size="12" fill="#64748b">{stats["original_count"]} 原创 · {stats["fork_count"]} Fork</text>

    <rect x="578" y="0" width="265" height="62" rx="12" fill="#0c1f21" stroke="#41b883" stroke-opacity="0.4"/>
    <text class="mono" x="596" y="24" font-size="10.5" fill="#6ee7b7" letter-spacing="1.2">CORE DUO</text>
    <text class="mono" x="596" y="49" font-size="21" font-weight="800" fill="#4ade80">{core_duo}</text>
    <text class="sans" x="825" y="48" text-anchor="end" font-size="12" fill="#64748b">全栈主力</text>

    <rect x="867" y="0" width="265" height="62" rx="12" fill="#210e24" stroke="#ff2e97" stroke-opacity="0.38"/>
    <text class="mono" x="885" y="24" font-size="10.5" fill="#f9a8d4" letter-spacing="1.2">{tile4_label}</text>
    <text class="mono" x="885" y="49" font-size="20" font-weight="800" fill="#ff4db8">{tile4_value}</text>
    <text class="sans" x="1114" y="48" text-anchor="end" font-size="12" fill="#64748b">{tile4_sub}</text>
  </g>

  <g clip-path="url(#dnaClip)">
    <rect x="34" y="148" width="1132" height="18" fill="#131a2e"/>
{rects_xml}
    <rect class="sweep" x="0" y="148" width="180" height="18" fill="url(#shimmer)"/>
  </g>

  <g transform="translate(34, 195)" class="mono" font-size="12.5">
{legends_xml}
    <text x="1132" y="0" text-anchor="end" fill="#64748b" font-size="11">LANG_DNA // PUBLIC ORIGINAL</text>
  </g>
</svg>
'''


def main() -> None:
    stats = collect_stats()
    OUTPUT.write_text(render_svg(stats), encoding="utf-8")
    print(f"Updated {OUTPUT}")


if __name__ == "__main__":
    main()
