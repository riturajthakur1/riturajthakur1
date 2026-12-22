#!/usr/bin/env python3
"""
Hermes-inspired GitHub Telemetry SVG generator for @riturajthakur1.
Uses Python 3 standard library only — zero external packages required.

Design tokens adapted from https://hermesagent.com/:
  - Canvas: #19192f (deep indigo-obsidian with subtle fine film grain)
  - Surface: #121226
  - Primary Accent: #0000f2 (electric Klein cobalt blue) / #1428ff / #0000c2
  - Highlight: #f2f2f2 / #ffffff / periwinkle #6c7bff
  - Muted: #9e9eb8 / #6f6f91
  - Fonts: Embedded Oswald (display headings) + Mona Sans (body) + system mono
  - Geometry: Sharp 0px Neo-Brutalist corners, dotted cobalt dividers,
              pixel-art rectilinear icons, duotone Klein-blue woodcut plates.

Modes:
  Live (GitHub Actions):
    python3 .github/scripts/generate_telemetry.py --out assets

  Offline / cached snapshot:
    python3 .github/scripts/generate_telemetry.py --stats gh_stats.json --events gh_events.json --out assets --skip-pagespeed
"""

import argparse
import base64
import json
import math
import os
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree as ET

USERNAME = "riturajthakur1"
PORTFOLIO_URL = "https://www.riturajthakur.me/"
SVG_W = 480
SVG_H = 940

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, "..", "assets"))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    createdAt
    followers { totalCount }
    following { totalCount }
    repositories(first: 50, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        diskUsage
        primaryLanguage { name color }
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            color
          }
        }
      }
    }
  }
}
"""


def b64_file(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def fetch_json(url, headers=None, data=None, timeout=15):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_stats(token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "riturajthakur1-telemetry",
    }
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    return fetch_json("https://api.github.com/graphql", headers=headers, data=payload, timeout=20)


def fetch_live_events(token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "riturajthakur1-telemetry",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/users/{USERNAME}/events/public?per_page=100"
    return fetch_json(url, headers=headers, timeout=20)


def fetch_pagespeed_scores(target_url):
    fallback = [
        ("PERFORMANCE", 98),
        ("ACCESSIBILITY", 100),
        ("BEST PRACTICES", 100),
        ("SEO", 100),
    ]
    api_key = os.environ.get("PAGESPEED_API_KEY", "").strip()
    params = [
        ("url", target_url),
        ("strategy", "desktop"),
        ("category", "performance"),
        ("category", "accessibility"),
        ("category", "best-practices"),
        ("category", "seo"),
    ]
    if api_key:
        params.append(("key", api_key))
    qs = urllib.parse.urlencode(params)
    url = f"https://www.googleapis.com/pagespeedonline/v5/runPagespeed?{qs}"
    try:
        data = fetch_json(url, headers={"User-Agent": "riturajthakur1-telemetry"}, timeout=35)
        cats = data["lighthouseResult"]["categories"]
        return [
            ("PERFORMANCE", round(cats["performance"]["score"] * 100)),
            ("ACCESSIBILITY", round(cats["accessibility"]["score"] * 100)),
            ("BEST PRACTICES", round(cats["best-practices"]["score"] * 100)),
            ("SEO", round(cats["seo"]["score"] * 100)),
        ]
    except Exception as exc:
        print(f"[warn] PageSpeed API unavailable ({exc}); using fallback scores.")
        return fallback


def cobalt_level(count, max_val):
    if count <= 0:
        return "#121226"
    ratio = count / max(max_val, 1)
    if ratio <= 0.25:
        return "#000080"
    if ratio <= 0.50:
        return "#0000c2"
    if ratio <= 0.75:
        return "#1428ff"
    return "#f2f2f2"


def iso_cobalt_colors(count, max_c):
    # Returns (top, left, right)
    if count <= 0:
        return ("#23234a", "#161634", "#0e0e24")
    r = count / max(max_c, 1)
    if r <= 0.20:
        return ("#0000c2", "#00008c", "#00005e")
    if r <= 0.45:
        return ("#1428ff", "#0000c2", "#000082")
    if r <= 0.72:
        return ("#6c7bff", "#1428ff", "#0000c2")
    return ("#f2f2f2", "#8f9bff", "#1428ff")


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def pixel_icon(kind, x, y):
    """Crisp 10x10 rectilinear bitmap-style icons inspired by hermesagent.com."""
    c = "#6c7bff"
    hi = "#f2f2f2"
    if kind == "clock":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="2" y="1" width="6" height="1" fill="{c}"/><rect x="2" y="8" width="6" height="1" fill="{c}"/>'
            f'<rect x="1" y="2" width="1" height="6" fill="{c}"/><rect x="8" y="2" width="1" height="6" fill="{c}"/>'
            f'<rect x="4" y="3" width="1.2" height="2.6" fill="{hi}"/><rect x="4" y="5" width="2.8" height="1.2" fill="{hi}"/>'
            f'</g>'
        )
    if kind == "users":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="2" y="1" width="3.5" height="3.2" fill="{c}"/>'
            f'<rect x="1" y="5.5" width="5.5" height="3.2" fill="{hi}"/>'
            f'<rect x="6.6" y="2.2" width="2.4" height="2.4" fill="{c}"/>'
            f'<rect x="7" y="5.8" width="2.5" height="2.5" fill="{c}"/>'
            f'</g>'
        )
    if kind == "repo":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1.5" y="1" width="7" height="8" fill="none" stroke="{c}" stroke-width="1.1"/>'
            f'<rect x="3.2" y="3" width="3.6" height="1.2" fill="{hi}"/>'
            f'<rect x="3.2" y="5.3" width="2.6" height="1.2" fill="{c}"/>'
            f'</g>'
        )
    if kind == "db":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1.5" y="1.5" width="7" height="1.8" fill="{hi}"/>'
            f'<rect x="1.5" y="4.3" width="7" height="1.8" fill="{c}"/>'
            f'<rect x="1.5" y="7.1" width="7" height="1.8" fill="#0000f2"/>'
            f'</g>'
        )
    if kind == "commit":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="0.5" y="4.3" width="9" height="1.4" fill="{c}"/>'
            f'<rect x="3.1" y="3.1" width="3.8" height="3.8" fill="{hi}"/>'
            f'<rect x="4.1" y="4.1" width="1.8" height="1.8" fill="#0000f2"/>'
            f'</g>'
        )
    if kind == "oss":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1" y="1" width="8" height="8" fill="#0000f2"/>'
            f'<rect x="2.6" y="5" width="1.6" height="1.6" fill="{hi}"/>'
            f'<rect x="4.2" y="6.2" width="1.6" height="1.2" fill="{hi}"/>'
            f'<rect x="5.8" y="3.6" width="1.6" height="2.6" fill="{hi}"/>'
            f'</g>'
        )
    if kind == "star":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="4.2" y="1" width="1.6" height="8" fill="{c}"/>'
            f'<rect x="1" y="4.2" width="8" height="1.6" fill="{c}"/>'
            f'<rect x="2.6" y="2.6" width="4.8" height="4.8" fill="{hi}"/>'
            f'<rect x="3.8" y="3.8" width="2.4" height="2.4" fill="#0000f2"/>'
            f'</g>'
        )
    if kind == "pr":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1.5" y="1.2" width="2.2" height="2.2" fill="{hi}"/>'
            f'<rect x="1.5" y="6.6" width="2.2" height="2.2" fill="{c}"/>'
            f'<rect x="2.1" y="3.4" width="1" height="3.2" fill="{c}"/>'
            f'<rect x="6.5" y="6.6" width="2.2" height="2.2" fill="{hi}"/>'
            f'<rect x="6.5" y="2.5" width="1.2" height="4.1" fill="{c}"/>'
            f'<rect x="4" y="1.8" width="3.7" height="1.1" fill="{c}"/>'
            f'</g>'
        )
    if kind == "issue":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1.2" y="1.2" width="7.6" height="7.6" fill="none" stroke="{c}" stroke-width="1.2"/>'
            f'<rect x="4" y="4" width="2" height="2" fill="{hi}"/>'
            f'</g>'
        )
    # streak lightning pixel bolt
    return (
        f'<g transform="translate({x},{y})">'
        f'<rect x="4.5" y="0.8" width="3" height="2" fill="{hi}"/>'
        f'<rect x="2.2" y="2.8" width="5.2" height="2" fill="#0000f2"/>'
        f'<rect x="3.5" y="4.8" width="4.2" height="1.8" fill="{hi}"/>'
        f'<rect x="2.2" y="6.6" width="3" height="2.4" fill="{c}"/>'
        f'</g>'
    )


def build_css(oswald_b64, mona_b64):
    return f"""
  @font-face {{
    font-family: 'OswaldH';
    font-style: normal;
    font-weight: 300 500;
    src: url(data:font/woff2;base64,{oswald_b64}) format('woff2');
  }}
  @font-face {{
    font-family: 'MonaH';
    font-style: normal;
    font-weight: 400 600;
    src: url(data:font/woff2;base64,{mona_b64}) format('woff2');
  }}
  text {{ font-family: 'MonaH', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
  .disp {{ font-family: 'OswaldH', 'Arial Narrow', Impact, sans-serif; letter-spacing: -0.02em; }}
  .mono {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; }}
  .eyebrow {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 8.2px; font-weight: 600; fill: #8f9bff; letter-spacing: 0.11em; }}
  .sec-disp {{ font-family: 'OswaldH', 'Arial Narrow', sans-serif; font-size: 19px; font-weight: 300; fill: #f2f2f2; letter-spacing: -0.015em; }}
  .tag-cap {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 7.6px; font-weight: 600; fill: #8f9bff; letter-spacing: 0.10em; }}
  .stat {{ font-size: 10.3px; fill: #e6e6f5; font-weight: 400; }}
  .body {{ font-size: 9.8px; fill: #d8d8ec; font-weight: 400; }}
  .muted {{ font-size: 9.0px; fill: #9e9eb8; }}
  .axis {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 7.5px; fill: #77779e; }}
  .val {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 7.0px; fill: #c6cbff; font-weight: 600; }}
"""


def plate_block(img_b64, tag_label):
    """Bespoke duotone Klein-blue engraving header plate with cyan/magenta RGB edge shimmer."""
    return f"""
      <!-- Chromatic aberration fringe lines (Hermes aesthetic) -->
      <rect x="20.5" y="16.5" width="437" height="97" fill="none" stroke="#00f0ff" stroke-opacity="0.55" stroke-width="1"/>
      <rect x="23.5" y="19.5" width="437" height="97" fill="none" stroke="#ff3df0" stroke-opacity="0.45" stroke-width="1"/>
      <image href="data:image/jpeg;base64,{img_b64}" x="22" y="18" width="436" height="96" preserveAspectRatio="xMidYMid slice"/>
      <!-- Subtle dark bottom vignette for tag legibility -->
      <rect x="22" y="18" width="436" height="96" fill="none" stroke="#0000f2" stroke-width="1.2"/>
      <!-- Crisp sharp-cornered cobalt tag chip -->
      <rect x="22" y="96" width="{len(tag_label) * 5.3 + 16:.1f}" height="18" fill="#0000f2"/>
      <text x="30" y="108" fill="#ffffff" font-size="7.6" font-weight="600" class="mono" letter-spacing="0.08em">{esc(tag_label)}</text>
    """


def dotted_divider(y):
    return f'<line x1="22" y1="{y}" x2="458" y2="{y}" stroke="#0000f2" stroke-opacity="0.75" stroke-width="1" stroke-dasharray="1.5 3.5"/>'


def build_svgs(user, events, scores, out_dir):
    os.makedirs(out_dir, exist_ok=True)

    oswald_b64 = b64_file(os.path.join(ASSETS_DIR, "fonts", "Oswald-latin.woff2"))
    mona_b64 = b64_file(os.path.join(ASSETS_DIR, "fonts", "MonaSans-latin.woff2"))
    plate_left_b64 = b64_file(os.path.join(ASSETS_DIR, "plate-left.jpg"))
    plate_right_b64 = b64_file(os.path.join(ASSETS_DIR, "plate-right.jpg"))
    css = build_css(oswald_b64, mona_b64)

    # --- Compute real metrics ---
    repos = user["repositories"]["nodes"]
    non_fork_count = user["repositories"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in repos)
    disk_mb = round(sum(r["diskUsage"] for r in repos) / 1024, 1)
    followers = user["followers"]["totalCount"]
    created_dt = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    joined_str = created_dt.strftime("%b %Y")

    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    total_contrib = cal["totalContributions"]
    prs = cc["totalPullRequestContributions"]
    issues = cc["totalIssueContributions"]
    all_days = [d for w in cal["weeks"] for d in w["contributionDays"]]

    streak = 0
    for day in reversed(all_days):
        if day["contributionCount"] > 0:
            streak += 1
        elif streak > 0:
            break

    lang_bytes = Counter()
    lang_colors = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_bytes[name] += edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#8f9bff"

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = [
        (name, round(size * 100.0 / total_bytes, 1), lang_colors[name])
        for name, size in lang_bytes.most_common(7)
    ]

    ist = timezone(timedelta(hours=5, minutes=30))
    hour_counts = Counter()
    day_counts = Counter()
    for e in events:
        dt = datetime.fromisoformat(e["created_at"].replace("Z", "+00:00")).astimezone(ist)
        hour_counts[dt.hour] += 1
        day_counts[dt.strftime("%a")] += 1

    hours_data = [hour_counts[h] for h in range(24)]
    days_order = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    days_data = [(d, day_counts[d]) for d in days_order]
    last_12 = [d["contributionCount"] for d in all_days[-12:]]

    shared_defs = """
      <filter id="grain">
        <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" stitchTiles="stitch"/>
        <feColorMatrix type="saturate" values="0"/>
      </filter>
      <linearGradient id="cobaltV" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#f2f2f2"/>
        <stop offset="32%" stop-color="#6c7bff"/>
        <stop offset="100%" stop-color="#0000f2"/>
      </linearGradient>
      <linearGradient id="cobaltH" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#0000c2"/>
        <stop offset="68%" stop-color="#1428ff"/>
        <stop offset="100%" stop-color="#f2f2f2"/>
      </linearGradient>
      <linearGradient id="gaugeGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#f2f2f2"/>
        <stop offset="45%" stop-color="#6c7bff"/>
        <stop offset="100%" stop-color="#0000f2"/>
      </linearGradient>
      <linearGradient id="headerBar" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#0000f2"/>
        <stop offset="50%" stop-color="#1428ff"/>
        <stop offset="100%" stop-color="#0000f2"/>
      </linearGradient>
    """

    # ==========================================================================
    # LEFT SVG (480 x 940): Plate + Identity + Overview + Habits + Tech Stack
    # ==========================================================================
    left = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SVG_W}" height="{SVG_H}" viewBox="0 0 {SVG_W} {SVG_H}">',
        f"<style>{css}</style>",
        f"<defs>{shared_defs}</defs>",
        # Deep indigo-obsidian canvas + fine grain + bold cobalt 3px sharp outer frame
        f'<rect x="0" y="0" width="{SVG_W}" height="{SVG_H}" fill="#19192f"/>',
        f'<rect x="3" y="3" width="{SVG_W - 6}" height="{SVG_H - 6}" filter="url(#grain)" opacity="0.045"/>',
        # Giant low-opacity watermark behind bottom section
        '<text x="240" y="906" text-anchor="middle" class="disp" font-size="112" font-weight="500" fill="#f2f2f2" opacity="0.032" letter-spacing="0.02em">RITURAJ</text>',
        f'<rect x="1.5" y="1.5" width="{SVG_W - 3}" height="{SVG_H - 3}" fill="none" stroke="#0000f2" stroke-width="3"/>',
    ]

    # Top woodcut plate
    left.append(plate_block(plate_left_b64, "// 00 · RITURAJ THAKUR · @RITURAJTHAKUR1"))

    # --- #01 IDENTITY ---
    left.append('<text x="22" y="137" class="eyebrow">#01 IDENTITY</text>')
    max_12 = max(last_12) if last_12 else 1
    left.append('<text x="307" y="137" text-anchor="end" class="axis">12D</text>')
    left.append('<g transform="translate(314, 129)">')
    for i, cnt in enumerate(last_12):
        col = cobalt_level(cnt, max_12)
        left.append(f'<rect x="{i * 12}" y="0" width="9" height="9" fill="{col}" stroke="#2c2c66" stroke-width="0.6"/>')
    left.append("</g>")

    left.append("""
      <text x="22" y="168" class="disp" font-size="26" font-weight="300" fill="#f2f2f2">Rituraj Thakur</text>
      <rect x="308" y="149" width="150" height="20" fill="url(#headerBar)"/>
      <text x="383" y="162" text-anchor="middle" fill="#ffffff" font-size="7.5" font-weight="600" class="mono" letter-spacing="0.09em">OPEN TO INTERNSHIPS</text>

      <!-- Sharp 0px About & Contact Box -->
      <rect x="22" y="179" width="436" height="93" fill="#121226" stroke="#2c2c66" stroke-width="1"/>
      <rect x="22" y="179" width="3" height="93" fill="#0000f2"/>
      <text x="36" y="200" class="body">2nd-year B.Tech AIML student in Mumbai · Tools &amp; Automation @ 4CE</text>
      <text x="36" y="217" class="body">Building end-to-end ML pipelines, agentic workflows &amp; WebGL tools</text>
      <text x="36" y="234" class="body">1st Place College SIH · OSS contributor (OpenFoodFacts, Panel)</text>
      <line x1="36" y1="246" x2="444" y2="246" stroke="#2c2c66" stroke-width="0.8"/>
      <text x="240" y="261" text-anchor="middle" fill="#9e9eb8" font-size="7.7" class="mono">riturajthakur.me · in/rituraj-thakur · x.com/vvv_cube0 · riturajthakur451@gmail.com</text>
    """)

    # --- #02 OVERVIEW ---
    left.append(dotted_divider(286))
    left.append('<text x="22" y="306" class="eyebrow">#02 OVERVIEW</text>')
    left_stats = [
        ("Joined GitHub " + joined_str, "clock"),
        (f"Followed by {followers} users", "users"),
        (f"{non_fork_count} Repositories (original)", "repo"),
        (f"{disk_mb} MB used across repos", "db"),
        (f"{total_contrib} contributions (past year)", "commit"),
    ]
    right_stats = [
        ("Contributed to 5+ OSS repos", "oss"),
        (f"{stars} Stargazers", "star"),
        (f"{prs} Pull Requests", "pr"),
        (f"{issues} Issues opened", "issue"),
        (f"{streak}-day current streak", "streak"),
    ]
    y0 = 329
    for i, (label, icon) in enumerate(left_stats):
        yy = y0 + i * 20
        left.append(pixel_icon(icon, 23, yy - 8.5))
        left.append(f'<text x="41" y="{yy}" class="stat">{esc(label)}</text>')
    for i, (label, icon) in enumerate(right_stats):
        yy = y0 + i * 20
        left.append(pixel_icon(icon, 250, yy - 8.5))
        left.append(f'<text x="268" y="{yy}" class="stat">{esc(label)}</text>')

    # --- #03 CODING HABITS ---
    left.append(dotted_divider(424))
    left.append('<text x="22" y="444" class="eyebrow">#03 CODING HABITS</text>')
    left.append('<text x="458" y="444" text-anchor="end" class="axis">IST · UTC+05:30</text>')
    left.append('<text x="22" y="469" class="sec-disp">Activity &amp; Rhythm</text>')

    max_h = max(hours_data) or 1
    chart_x = 26
    chart_y_bottom = 558
    chart_max_h = 68
    bar_w = 11.6
    bar_gap = 6.4
    left.append(f'<line x1="22" y1="{chart_y_bottom}" x2="458" y2="{chart_y_bottom}" stroke="#2c2c66" stroke-width="1"/>')
    for h, val in enumerate(hours_data):
        x = chart_x + h * (bar_w + bar_gap)
        bh = 3 if val == 0 else max(6, round((val / max_h) * chart_max_h))
        y = chart_y_bottom - bh
        fill = "#121226" if val == 0 else "url(#cobaltV)"
        left.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bh}" fill="{fill}"/>')
        if val >= 6:
            left.append(f'<text x="{x + bar_w / 2:.1f}" y="{y - 4:.1f}" text-anchor="middle" class="val">{val}</text>')
        left.append(f'<text x="{x + bar_w / 2:.1f}" y="{chart_y_bottom + 12}" text-anchor="middle" class="axis">{h:02d}</text>')

    # Subcharts: BY DAY & RECENT FOCUS
    left.append('<text x="24" y="597" class="tag-cap">BY DAY</text>')
    max_d = max(v for _, v in days_data) or 1
    dx0 = 26
    dy_bottom = 678
    d_max_h = 56
    d_w = 17.5
    d_gap = 10.5
    left.append(f'<line x1="22" y1="{dy_bottom}" x2="218" y2="{dy_bottom}" stroke="#2c2c66" stroke-width="1"/>')
    for i, (label, val) in enumerate(days_data):
        x = dx0 + i * (d_w + d_gap)
        bh = 3 if val == 0 else max(7, round((val / max_d) * d_max_h))
        y = dy_bottom - bh
        left.append(f'<rect x="{x:.1f}" y="{y}" width="{d_w}" height="{bh}" fill="url(#cobaltV)"/>')
        left.append(f'<text x="{x + d_w / 2:.1f}" y="{y - 4}" text-anchor="middle" class="val">{val}</text>')
        left.append(f'<text x="{x + d_w / 2:.1f}" y="{dy_bottom + 12}" text-anchor="middle" class="axis">{label}</text>')

    left.append('<text x="246" y="597" class="tag-cap">RECENT FOCUS</text>')
    ly0 = 619
    for i, (lname, pct, _) in enumerate(top_langs[:4]):
        yy = ly0 + i * 20
        short = "Jupyter" if lname == "Jupyter Notebook" else lname
        bar_track_x = 304
        bar_track_w = 114
        fill_w = max(4, round((pct / 100.0) * bar_track_w))
        left.append(f'<text x="296" y="{yy + 3}" text-anchor="end" class="muted">{esc(short)}</text>')
        left.append(f'<rect x="{bar_track_x}" y="{yy - 4}" width="{bar_track_w}" height="7" fill="#121226" stroke="#2c2c66" stroke-width="0.7"/>')
        left.append(f'<rect x="{bar_track_x}" y="{yy - 4}" width="{fill_w}" height="7" fill="url(#cobaltH)"/>')
        left.append(f'<text x="{bar_track_x + bar_track_w + 6}" y="{yy + 3}" class="val">{pct:.1f}%</text>')

    # --- #04 TECH STACK ---
    left.append(dotted_divider(712))
    left.append('<text x="22" y="732" class="eyebrow">#04 TECH STACK</text>')
    left.append('<text x="22" y="757" class="sec-disp">Tools &amp; Stack</text>')

    tech_groups = [
        ("AI / ML & DATA", [
            ("Python", "#6c7bff"),
            ("PyTorch", "#f2f2f2"),
            ("scikit-learn", "#0000f2"),
            ("Pandas", "#8f9bff"),
            ("NumPy", "#4dabcf"),
            ("LangGraph", "#00f0ff"),
        ]),
        ("FULL-STACK & WEB", [
            ("TypeScript", "#1428ff"),
            ("Next.js", "#f2f2f2"),
            ("FastAPI", "#00f0ff"),
            ("Astro", "#ff3df0"),
            ("Three.js", "#8f9bff"),
            ("Tailwind", "#38bdf8"),
        ]),
        ("AUTOMATION & INFRA", [
            ("n8n", "#ff3df0"),
            ("MongoDB", "#6c7bff"),
            ("Git", "#f2f2f2"),
            ("GH Actions", "#0000f2"),
            ("Vercel", "#f2f2f2"),
            ("Render", "#00f0ff"),
        ]),
    ]

    band_y = 777
    for g_idx, (group_name, items) in enumerate(tech_groups):
        gy = band_y + g_idx * 48
        left.append(f'<text x="22" y="{gy}" class="tag-cap">{esc(group_name)}</text>')
        gap = 6
        raw_weights = [len(label) + 4.3 for label, _ in items]
        total_w_weight = sum(raw_weights)
        usable_w = 436 - gap * (len(items) - 1)
        px = 22.0
        for item_i, (label, sq_col) in enumerate(items):
            pw = (458.0 - px) if item_i == len(items) - 1 else round(usable_w * (raw_weights[item_i] / total_w_weight), 1)
            py = gy + 7
            left.append(f'<rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="23" fill="#121226" stroke="#2c2c66" stroke-width="0.9"/>')
            left.append(f'<rect x="{px + 7.5:.1f}" y="{py + 8.5}" width="5.5" height="5.5" fill="{sq_col}"/>')
            left.append(f'<text x="{px + 17.0:.1f}" y="{py + 14.8}" fill="#f2f2f2" font-size="8.6" font-weight="500">{esc(label)}</text>')
            px += pw + gap

    left.append('<text x="22" y="925" class="axis">// LIVE TELEMETRY · SYNCED VIA GITHUB ACTIONS (IST)</text>')
    left.append("</svg>")

    # ==========================================================================
    # RIGHT SVG (480 x 940): Plate + PageSpeed + 3D Iso + Languages + Work + OSS
    # ==========================================================================
    right = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SVG_W}" height="{SVG_H}" viewBox="0 0 {SVG_W} {SVG_H}">',
        f"<style>{css}</style>",
        f"<defs>{shared_defs}</defs>",
        f'<rect x="0" y="0" width="{SVG_W}" height="{SVG_H}" fill="#19192f"/>',
        f'<rect x="3" y="3" width="{SVG_W - 6}" height="{SVG_H - 6}" filter="url(#grain)" opacity="0.045"/>',
        # Giant low-opacity watermark behind bottom section
        '<text x="240" y="910" text-anchor="middle" class="disp" font-size="94" font-weight="500" fill="#f2f2f2" opacity="0.032" letter-spacing="0.02em">TELEMETRY</text>',
        f'<rect x="1.5" y="1.5" width="{SVG_W - 3}" height="{SVG_H - 3}" fill="none" stroke="#0000f2" stroke-width="3"/>',
    ]

    # Top woodcut plate
    right.append(plate_block(plate_right_b64, "// 01 · TELEMETRY · PORTFOLIO & WORK"))

    # --- #05 PAGESPEED ---
    right.append('<text x="22" y="137" class="eyebrow">#05 PAGESPEED</text>')
    right.append('<text x="458" y="137" text-anchor="end" class="axis">riturajthakur.me</text>')
    right.append('<text x="22" y="163" class="sec-disp">Site Performance</text>')

    ring_r = 28
    circumference = 2 * math.pi * ring_r
    for i, (label, val) in enumerate(scores):
        cx = 76 + i * 110
        cy = 213
        offset = circumference * (1 - val / 100.0)
        right.append(f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="#121226" stroke="#2c2c66" stroke-width="4"/>')
        right.append(
            f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="none" stroke="url(#gaugeGrad)" stroke-width="4.5" '
            f'stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        right.append(f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" class="disp" font-size="20" font-weight="400" fill="#f2f2f2">{val}</text>')
        right.append(f'<text x="{cx}" y="{cy + 46}" text-anchor="middle" class="axis" letter-spacing="0.06em">{esc(label)}</text>')

    # --- #06 CONTRIBUTIONS (3D Isometric Cobalt & White Prism City) ---
    right.append(dotted_divider(286))
    right.append('<text x="22" y="306" class="eyebrow">#06 CONTRIBUTIONS</text>')
    right.append('<text x="22" y="331" class="sec-disp">3D Isometric Calendar</text>')

    weeks_18 = cal["weeks"][-18:]
    max_c = max(d["contributionCount"] for w in weeks_18 for d in w["contributionDays"]) or 1
    tile_x = 9.0
    tile_y = 4.5
    origin_x = 112.0
    origin_y = 358.0
    iso_elems = []
    for w_idx, week in enumerate(weeks_18):
        for d_idx, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            h = 3.0 if cnt == 0 else min(28.0, 6.0 + (cnt / max_c) * 22.0)
            cx = origin_x + (w_idx - d_idx) * tile_x
            cy = origin_y + (w_idx + d_idx) * tile_y
            top_col, left_col, right_col = iso_cobalt_colors(cnt, max_c)
            tx, ty = cx, cy - h
            top_pts = f"{tx:.1f},{ty - tile_y:.1f} {tx + tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {tx - tile_x:.1f},{ty:.1f}"
            left_pts = f"{tx - tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {cx:.1f},{cy + tile_y:.1f} {cx - tile_x:.1f},{cy:.1f}"
            right_pts = f"{tx + tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {cx:.1f},{cy + tile_y:.1f} {cx + tile_x:.1f},{cy:.1f}"
            iso_elems.append(f'<polygon points="{left_pts}" fill="{left_col}" stroke="#19192f" stroke-width="0.35"/>')
            iso_elems.append(f'<polygon points="{right_pts}" fill="{right_col}" stroke="#19192f" stroke-width="0.35"/>')
            iso_elems.append(f'<polygon points="{top_pts}" fill="{top_col}" stroke="#19192f" stroke-width="0.35"/>')

    right.append('<g transform="translate(0, -10)">')
    right.extend(iso_elems)
    right.append("</g>")

    recent_18_total = sum(d["contributionCount"] for w in weeks_18 for d in w["contributionDays"])
    right.append(f"""
      <g transform="translate(312, 344)">
        <rect x="0" y="0" width="146" height="96" fill="#121226" stroke="#0000f2" stroke-width="1"/>
        <rect x="0" y="0" width="146" height="3" fill="#0000f2"/>
        <text x="13" y="23" class="axis" letter-spacing="0.08em">CURRENT STREAK</text>
        <text x="13" y="46" class="disp" font-size="22" font-weight="400" fill="#f2f2f2">{streak} DAYS</text>
        <line x1="13" y1="56" x2="133" y2="56" stroke="#2c2c66" stroke-width="0.8"/>
        <text x="13" y="72" class="axis" letter-spacing="0.08em">PAST 18 WEEKS</text>
        <text x="13" y="88" class="mono" font-size="11.5" font-weight="600" fill="#8f9bff">{recent_18_total} <tspan fill="#9e9eb8" font-size="8.5" font-weight="400">CONTRIBS</tspan></text>
      </g>
    """)

    # --- #07 LANGUAGES ---
    right.append(dotted_divider(468))
    right.append('<text x="22" y="488" class="eyebrow">#07 LANGUAGES</text>')
    bar_x, bar_y, bar_total_w, bar_h = 22, 500, 436, 11
    cx_bar = bar_x
    for i, (_, pct, lcol) in enumerate(top_langs):
        seg_w = (bar_total_w - (cx_bar - bar_x)) if i == len(top_langs) - 1 else (pct / 100.0) * bar_total_w
        right.append(f'<rect x="{cx_bar:.2f}" y="{bar_y}" width="{max(2, seg_w):.2f}" height="{bar_h}" fill="{lcol}"/>')
        cx_bar += seg_w
    right.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_total_w}" height="{bar_h}" fill="none" stroke="#2c2c66" stroke-width="0.8"/>')

    legend_positions = [
        (22, 529), (138, 529), (274, 529), (370, 529),
        (22, 548), (138, 548), (274, 548),
    ]
    for i, (lname, pct, lcol) in enumerate(top_langs):
        lx, ly = legend_positions[i]
        display_name = "Jupyter" if lname == "Jupyter Notebook" else lname
        right.append(f'<rect x="{lx}" y="{ly - 6.5}" width="6" height="6" fill="{lcol}"/>')
        right.append(f'<text x="{lx + 10}" y="{ly}" class="muted">{esc(display_name)} <tspan fill="#f2f2f2" class="mono">{pct:.1f}%</tspan></text>')

    # --- #08 SELECTED WORK ---
    right.append(dotted_divider(568))
    right.append('<text x="22" y="588" class="eyebrow">#08 SELECTED WORK</text>')
    right.append('<text x="22" y="613" class="sec-disp">Featured Builds</text>')

    projects = [
        ("MindMetric", "LIVE", True,
         "ML mental health estimator (0–10)",
         "from 12 habits · Random Forest",
         "Python · FastAPI · Next.js"),
        ("4CE Workbench", "3D", False,
         "Sovereign on-prem AI workbench",
         "with GLSL shaders & Web Audio",
         "Next.js 15 · Three.js · GLSL"),
        ("India AI Trip Planner", "AI", False,
         "Stateful catalog-grounded travel",
         "agent · zero hallucinated stays",
         "LangGraph · Gemini · Python"),
        ("Lernova Attendsheets", "APP", False,
         "Multi-role academic attendance &",
         "anti-proxy QR session tracking",
         "TypeScript · React · QR"),
    ]

    card_w, card_h = 212, 76
    for idx, (title, pill, is_featured, line1, line2, tags) in enumerate(projects):
        col = idx % 2
        row = idx // 2
        cx = 22 + col * (card_w + 12)
        cy = 624 + row * (card_h + 10)
        border_col = "#0000f2" if is_featured else "#2c2c66"
        right.append(f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" fill="#121226" stroke="{border_col}" stroke-width="1"/>')
        if is_featured:
            right.append(f'<rect x="{cx}" y="{cy}" width="{card_w}" height="2.5" fill="#0000f2"/>')
        pill_w = 32 if len(pill) <= 3 else 36
        pill_bg = "#0000f2" if is_featured else "#19192f"
        pill_border = "#0000f2" if is_featured else "#6c7bff"
        pill_fg = "#ffffff" if is_featured else "#8f9bff"
        right.append(f'<text x="{cx + 11}" y="{cy + 19}" class="disp" font-size="14" font-weight="400" fill="#f2f2f2">{esc(title)}</text>')
        right.append(f'<rect x="{cx + card_w - pill_w - 9}" y="{cy + 8}" width="{pill_w}" height="14" fill="{pill_bg}" stroke="{pill_border}" stroke-width="0.8"/>')
        right.append(f'<text x="{cx + card_w - pill_w / 2 - 9:.1f}" y="{cy + 17.7}" text-anchor="middle" fill="{pill_fg}" font-size="7.2" font-weight="600" class="mono">{esc(pill)}</text>')
        right.append(f'<text x="{cx + 11}" y="{cy + 36}" fill="#9e9eb8" font-size="9.0">{esc(line1)}</text>')
        right.append(f'<text x="{cx + 11}" y="{cy + 48}" fill="#9e9eb8" font-size="9.0">{esc(line2)}</text>')
        right.append(f'<line x1="{cx + 11}" y1="{cy + 57}" x2="{cx + card_w - 11}" y2="{cy + 57}" stroke="#2c2c66" stroke-width="0.6"/>')
        right.append(f'<text x="{cx + 11}" y="{cy + 69}" fill="#8f9bff" font-size="7.9" class="mono">{esc(tags)}</text>')

    right.append('<text x="22" y="801" fill="#9e9eb8" font-size="8.4">Also: <tspan fill="#f2f2f2">Dental Clinic AI Call Agent</tspan> (n8n · Whisper) · <tspan fill="#f2f2f2">Sarvam Coding Agents</tspan> (Astro)</text>')

    # --- #09 OPEN SOURCE ---
    right.append(dotted_divider(813))
    right.append('<text x="22" y="830" class="eyebrow">#09 OPEN SOURCE</text>')

    oss_grid = [
        ("openfoodfacts-explorer", "#ff3df0", "Svelte"),
        ("holoviz/panel", "#00f0ff", "Python"),
        ("openfoodfacts-python", "#6c7bff", "SDK"),
        ("WikiEduDashboard", "#f2f2f2", "Ruby"),
    ]
    for idx, (rname, sq_col, rtag) in enumerate(oss_grid):
        col = idx % 2
        row = idx // 2
        ox = 22 + col * 224
        oy = 839 + row * 24
        right.append(f'<rect x="{ox}" y="{oy}" width="212" height="19" fill="#121226" stroke="#2c2c66" stroke-width="0.8"/>')
        right.append(f'<rect x="{ox + 7}" y="{oy + 6.5}" width="5.5" height="5.5" fill="{sq_col}"/>')
        right.append(f'<text x="{ox + 17}" y="{oy + 12.6}" fill="#f2f2f2" font-size="8.4" class="mono">{esc(rname)}</text>')
        right.append(f'<text x="{ox + 204}" y="{oy + 12.4}" text-anchor="end" fill="#77779e" font-size="7.7" class="mono">{esc(rtag)}</text>')

    pills = [
        ("1ST · COLLEGE SIH", "#0000f2", "#0000f2", "#ffffff", 22, 136),
        ("4CE · AUTOMATION", "#121226", "#6c7bff", "#f2f2f2", 168, 138),
        ("ACTIVE OSS CONTRIB", "#121226", "#2c2c66", "#9e9eb8", 316, 142),
    ]
    for label, bg, bdr, fg, px, pw in pills:
        right.append(f'<rect x="{px}" y="889" width="{pw}" height="20" fill="{bg}" stroke="{bdr}" stroke-width="0.9"/>')
        right.append(f'<text x="{px + pw / 2:.1f}" y="902" text-anchor="middle" fill="{fg}" font-size="7.6" font-weight="600" class="mono" letter-spacing="0.06em">{esc(label)}</text>')

    right.append('<text x="22" y="925" class="axis">// SNAPSHOT @RITURAJTHAKUR1 · AUTO-REFRESH 12H</text>')
    right.append("</svg>")

    left_path = os.path.join(out_dir, "metrics-left.svg")
    right_path = os.path.join(out_dir, "metrics-right.svg")
    left_svg = "\n".join(left)
    right_svg = "\n".join(right)

    with open(left_path, "w", encoding="utf-8") as f:
        f.write(left_svg)
    with open(right_path, "w", encoding="utf-8") as f:
        f.write(right_svg)

    ET.parse(left_path)
    ET.parse(right_path)
    print(f"Generated & XML-validated:\n - {left_path} ({len(left_svg)} bytes)\n - {right_path} ({len(right_svg)} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Generate Hermes-styled GitHub Telemetry SVGs.")
    parser.add_argument("--stats", help="Path to cached gh_stats.json")
    parser.add_argument("--events", help="Path to cached gh_events.json")
    parser.add_argument("--out", default="assets", help="Output directory for SVGs")
    parser.add_argument("--skip-pagespeed", action="store_true", help="Skip live PageSpeed API call")
    args = parser.parse_args()

    if args.stats and args.events:
        with open(args.stats, "r", encoding="utf-8") as f:
            stats_raw = json.load(f)
        with open(args.events, "r", encoding="utf-8") as f:
            events_raw = json.load(f)
    else:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if not token:
            raise SystemExit("GITHUB_TOKEN environment variable is required in live mode.")
        stats_raw = fetch_live_stats(token)
        events_raw = fetch_live_events(token)

    user = stats_raw["data"]["user"]
    scores = (
        [
            ("PERFORMANCE", 98),
            ("ACCESSIBILITY", 100),
            ("BEST PRACTICES", 100),
            ("SEO", 100),
        ]
        if args.skip_pagespeed
        else fetch_pagespeed_scores(PORTFOLIO_URL)
    )
    build_svgs(user, events_raw, scores, args.out)


if __name__ == "__main__":
    main()
