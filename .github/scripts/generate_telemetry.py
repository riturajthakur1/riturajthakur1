#!/usr/bin/env python3
"""
Hermes-inspired full-width (900px) scrollable GitHub Telemetry SVG generator
for @riturajthakur1. Uses Python 3 standard library only — zero external deps.

Outputs 5 vertically stacked editorial chapters into `assets/`:
  1. telemetry-hero.svg      (900x460)  — Engraving Plate + Identity & Bio
  2. telemetry-activity.svg  (900x640)  — KPI Overview + 24h/Day/Focus IST Charts
  3. telemetry-calendar.svg  (900x680)  — Engraving Plate + PageSpeed + 26W 3D Iso + Languages
  4. telemetry-work.svg      (900x540)  — Featured Builds 2x2 Showcase + Also Built
  5. telemetry-stack.svg     (900x540)  — Tech Stack Bands + OSS Repos & Highlights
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
W = 900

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


def pixel_icon(kind, x, y, s=1.2):
    c = "#6c7bff"
    hi = "#f2f2f2"
    if kind == "clock":
        body = (
            f'<rect x="2" y="1" width="6" height="1" fill="{c}"/><rect x="2" y="8" width="6" height="1" fill="{c}"/>'
            f'<rect x="1" y="2" width="1" height="6" fill="{c}"/><rect x="8" y="2" width="1" height="6" fill="{c}"/>'
            f'<rect x="4" y="3" width="1.2" height="2.6" fill="{hi}"/><rect x="4" y="5" width="2.8" height="1.2" fill="{hi}"/>'
        )
    elif kind == "users":
        body = (
            f'<rect x="2" y="1" width="3.5" height="3.2" fill="{c}"/>'
            f'<rect x="1" y="5.5" width="5.5" height="3.2" fill="{hi}"/>'
            f'<rect x="6.6" y="2.2" width="2.4" height="2.4" fill="{c}"/>'
            f'<rect x="7" y="5.8" width="2.5" height="2.5" fill="{c}"/>'
        )
    elif kind == "db":
        body = (
            f'<rect x="1.5" y="1.5" width="7" height="1.8" fill="{hi}"/>'
            f'<rect x="1.5" y="4.3" width="7" height="1.8" fill="{c}"/>'
            f'<rect x="1.5" y="7.1" width="7" height="1.8" fill="#0000f2"/>'
        )
    elif kind == "oss":
        body = (
            f'<rect x="1" y="1" width="8" height="8" fill="#0000f2"/>'
            f'<rect x="2.6" y="5" width="1.6" height="1.6" fill="{hi}"/>'
            f'<rect x="4.2" y="6.2" width="1.6" height="1.2" fill="{hi}"/>'
            f'<rect x="5.8" y="3.6" width="1.6" height="2.6" fill="{hi}"/>'
        )
    elif kind == "star":
        body = (
            f'<rect x="4.2" y="1" width="1.6" height="8" fill="{c}"/>'
            f'<rect x="1" y="4.2" width="8" height="1.6" fill="{c}"/>'
            f'<rect x="2.6" y="2.6" width="4.8" height="4.8" fill="{hi}"/>'
            f'<rect x="3.8" y="3.8" width="2.4" height="2.4" fill="#0000f2"/>'
        )
    else:
        body = (
            f'<rect x="1.2" y="1.2" width="7.6" height="7.6" fill="none" stroke="{c}" stroke-width="1.2"/>'
            f'<rect x="4" y="4" width="2" height="2" fill="{hi}"/>'
        )
    return f'<g transform="translate({x},{y}) scale({s})">{body}</g>'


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
  .eyebrow {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 10.5px; font-weight: 600; fill: #8f9bff; letter-spacing: 0.12em; }}
  .sec-disp {{ font-family: 'OswaldH', 'Arial Narrow', sans-serif; font-size: 28px; font-weight: 300; fill: #f2f2f2; letter-spacing: -0.015em; }}
  .tag-cap {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 9.8px; font-weight: 600; fill: #8f9bff; letter-spacing: 0.11em; }}
  .body {{ font-size: 13.5px; fill: #d8d8ec; font-weight: 400; }}
  .muted {{ font-size: 11.5px; fill: #9e9eb8; }}
  .axis {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 9.5px; fill: #7c7ca6; }}
  .val {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; font-size: 9.2px; fill: #c6cbff; font-weight: 600; }}
"""


SHARED_DEFS = """
  <filter id="grain">
    <feTurbulence type="fractalNoise" baseFrequency="0.80" numOctaves="2" stitchTiles="stitch"/>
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


def svg_shell(height, css, inner, watermark=None, wm_size=120, wm_y=None):
    wm = ""
    if watermark:
        yy = wm_y if wm_y is not None else height - 38
        wm = f'<text x="{W / 2:.0f}" y="{yy}" text-anchor="middle" class="disp" font-size="{wm_size}" font-weight="500" fill="#f2f2f2" opacity="0.030" letter-spacing="0.03em">{esc(watermark)}</text>'
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}">',
        f"<style>{css}</style>",
        f"<defs>{SHARED_DEFS}</defs>",
        f'<rect x="0" y="0" width="{W}" height="{height}" fill="#19192f"/>',
        f'<rect x="3" y="3" width="{W - 6}" height="{height - 6}" filter="url(#grain)" opacity="0.042"/>',
        wm,
        f'<rect x="1.5" y="1.5" width="{W - 3}" height="{height - 3}" fill="none" stroke="#0000f2" stroke-width="3"/>',
        inner,
        "</svg>",
    ])


def plate_block(img_b64, tag_label, x=24, y=20, w=852, h=184):
    chip_w = len(tag_label) * 6.5 + 24
    return f"""
      <rect x="{x - 1.5}" y="{y - 1.5}" width="{w + 1}" height="{h + 1}" fill="none" stroke="#00f0ff" stroke-opacity="0.55" stroke-width="1.2"/>
      <rect x="{x + 1.5}" y="{y + 1.5}" width="{w + 1}" height="{h + 1}" fill="none" stroke="#ff3df0" stroke-opacity="0.45" stroke-width="1.2"/>
      <image href="data:image/jpeg;base64,{img_b64}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>
      <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#0000f2" stroke-width="1.4"/>
      <rect x="{x}" y="{y + h - 24}" width="{chip_w:.1f}" height="24" fill="#0000f2"/>
      <text x="{x + 12}" y="{y + h - 8.5}" fill="#ffffff" font-size="9.5" font-weight="600" class="mono" letter-spacing="0.08em">{esc(tag_label)}</text>
    """


def dotted_divider(y):
    return f'<line x1="24" y1="{y}" x2="{W - 24}" y2="{y}" stroke="#0000f2" stroke-opacity="0.75" stroke-width="1.2" stroke-dasharray="2 4"/>'


def write_and_validate(out_dir, filename, content):
    path = os.path.join(out_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    ET.parse(path)
    print(f" - {path} ({len(content)} bytes)")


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
    total_commits = cc["totalCommitContributions"]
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

    print("Generated & XML-validated:")

    # ==========================================================================
    # CHAPTER 1: telemetry-hero.svg (900 x 460)
    # ==========================================================================
    max_12 = max(last_12) if last_12 else 1
    spark = []
    for i, cnt in enumerate(last_12):
        col = cobalt_level(cnt, max_12)
        spark.append(f'<rect x="{i * 15}" y="0" width="12" height="12" fill="{col}" stroke="#2c2c66" stroke-width="0.8"/>')

    hero_inner = f"""
      {plate_block(plate_left_b64, "// 00 · RITURAJ THAKUR · @RITURAJTHAKUR1", x=24, y=20, w=852, h=184)}
      <text x="24" y="232" class="eyebrow">#01 IDENTITY</text>
      <text x="684" y="232" text-anchor="end" class="axis">LAST 12 DAYS</text>
      <g transform="translate(696, 221)">{"".join(spark)}</g>

      <text x="24" y="278" class="disp" font-size="42" font-weight="300" fill="#f2f2f2">Rituraj Thakur</text>
      <rect x="614" y="248" width="262" height="30" fill="url(#headerBar)"/>
      <text x="745" y="267" text-anchor="middle" fill="#ffffff" font-size="10.2" font-weight="600" class="mono" letter-spacing="0.09em">OPEN TO AI/ML &amp; SWE INTERNSHIPS</text>

      <rect x="24" y="296" width="852" height="138" fill="#121226" stroke="#2c2c66" stroke-width="1.2"/>
      <rect x="24" y="296" width="4" height="138" fill="#0000f2"/>
      <text x="48" y="328" class="body">2nd-year B.Tech AIML student based in Mumbai, India  ·  Tools &amp; Automation team member @ 4CE</text>
      <text x="48" y="354" class="body">Building end-to-end ML pipelines, catalog-grounded agentic workflows &amp; interactive WebGL interfaces</text>
      <text x="48" y="380" class="body">1st Place at college-level Smart India Hackathon (SIH)  ·  OSS contributor (OpenFoodFacts, HoloViz Panel, WikiEdu)</text>
      <line x1="48" y1="397" x2="854" y2="397" stroke="#2c2c66" stroke-width="0.9"/>
      <text x="450" y="418" text-anchor="middle" fill="#9e9eb8" font-size="10.8" class="mono">riturajthakur.me  ·  linkedin.com/in/rituraj-thakur  ·  x.com/vvv_cube0  ·  riturajthakur451@gmail.com</text>
    """
    write_and_validate(out_dir, "telemetry-hero.svg", svg_shell(460, css, hero_inner))

    # ==========================================================================
    # CHAPTER 2: telemetry-activity.svg (900 x 640)
    # ==========================================================================
    kpis = [
        (str(non_fork_count), "ORIGINAL REPOS", "NON-FORK PUBLIC"),
        (str(total_contrib), "CONTRIBUTIONS", "PAST 12 MONTHS"),
        (f"{streak} DAYS", "CURRENT STREAK", "ACTIVE DAILY"),
        (str(prs), "PULL REQUESTS", "MERGED & OPENED"),
    ]
    kpi_parts = []
    for i, (num, lbl, sub) in enumerate(kpis):
        kx = 24 + i * (201 + 16)
        kpi_parts.append(f'<rect x="{kx}" y="46" width="201" height="86" fill="#121226" stroke="#2c2c66" stroke-width="1"/>')
        kpi_parts.append(f'<rect x="{kx}" y="46" width="201" height="3.5" fill="#0000f2"/>')
        kpi_parts.append(f'<text x="{kx + 18}" y="86" class="disp" font-size="34" font-weight="400" fill="#f2f2f2">{esc(num)}</text>')
        kpi_parts.append(f'<text x="{kx + 18}" y="106" class="tag-cap">{esc(lbl)}</text>')
        kpi_parts.append(f'<text x="{kx + 18}" y="121" class="axis">{esc(sub)}</text>')

    secondary_left = [
        ("Joined GitHub " + joined_str, "clock", 42, 169),
        (f"Followed by {followers} users", "users", 322, 169),
        (f"{disk_mb} MB used across repos", "db", 602, 169),
        ("Contributed to 5+ OSS repos", "oss", 42, 193),
        (f"{stars} Stargazers earned", "star", 322, 193),
        (f"{issues} Issues opened", "issue", 602, 193),
    ]
    sec_parts = ['<rect x="24" y="146" width="852" height="60" fill="#121226" stroke="#2c2c66" stroke-width="0.9"/>']
    for label, icon, sx, sy in secondary_left:
        sec_parts.append(pixel_icon(icon, sx, sy - 10, s=1.2))
        sec_parts.append(f'<text x="{sx + 20}" y="{sy}" fill="#e6e6f5" font-size="12.2">{esc(label)}</text>')

    # 24-hour IST vertical bar chart
    max_h = max(hours_data) or 1
    hx0 = 30
    hy_bottom = 424
    h_max = 112
    hb_w = 24
    hb_gap = 11.4
    hour_bars = [f'<line x1="24" y1="{hy_bottom}" x2="876" y2="{hy_bottom}" stroke="#2c2c66" stroke-width="1.2"/>']
    for h, val in enumerate(hours_data):
        x = hx0 + h * (hb_w + hb_gap)
        bh = 4 if val == 0 else max(8, round((val / max_h) * h_max))
        y = hy_bottom - bh
        fill = "#121226" if val == 0 else "url(#cobaltV)"
        hour_bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{hb_w}" height="{bh}" fill="{fill}"/>')
        if val >= 3:
            hour_bars.append(f'<text x="{x + hb_w / 2:.1f}" y="{y - 5:.1f}" text-anchor="middle" class="val">{val}</text>')
        hour_bars.append(f'<text x="{x + hb_w / 2:.1f}" y="{hy_bottom + 15}" text-anchor="middle" class="axis">{h:02d}</text>')

    # Weekday vertical bars
    max_d = max(v for _, v in days_data) or 1
    dx0 = 30
    dy_bottom = 598
    d_max = 84
    dw = 38
    dgap = 20
    day_bars = [f'<line x1="24" y1="{dy_bottom}" x2="430" y2="{dy_bottom}" stroke="#2c2c66" stroke-width="1.2"/>']
    for i, (label, val) in enumerate(days_data):
        x = dx0 + i * (dw + dgap)
        bh = 4 if val == 0 else max(9, round((val / max_d) * d_max))
        y = dy_bottom - bh
        day_bars.append(f'<rect x="{x}" y="{y}" width="{dw}" height="{bh}" fill="url(#cobaltV)"/>')
        day_bars.append(f'<text x="{x + dw / 2}" y="{y - 5}" text-anchor="middle" class="val">{val}</text>')
        day_bars.append(f'<text x="{x + dw / 2}" y="{dy_bottom + 16}" text-anchor="middle" class="axis">{label.upper()}</text>')

    # Recent language focus bars
    focus_bars = []
    for i, (lname, pct, _) in enumerate(top_langs[:4]):
        yy = 514 + i * 28
        short = "Jupyter" if lname == "Jupyter Notebook" else lname
        track_x = 562
        track_w = 252
        fill_w = max(8, round((pct / 100.0) * track_w))
        focus_bars.append(f'<text x="550" y="{yy + 4}" text-anchor="end" fill="#e6e6f5" font-size="12">{esc(short)}</text>')
        focus_bars.append(f'<rect x="{track_x}" y="{yy - 7}" width="{track_w}" height="12" fill="#121226" stroke="#2c2c66" stroke-width="0.9"/>')
        focus_bars.append(f'<rect x="{track_x}" y="{yy - 7}" width="{fill_w}" height="12" fill="url(#cobaltH)"/>')
        focus_bars.append(f'<text x="{track_x + track_w + 10}" y="{yy + 4}" class="val" font-size="10.5">{pct:.1f}%</text>')

    activity_inner = f"""
      <text x="24" y="32" class="eyebrow">#02 OVERVIEW</text>
      <text x="876" y="32" text-anchor="end" class="axis">LIVE ACCOUNT METRICS</text>
      {"".join(kpi_parts)}
      {"".join(sec_parts)}
      {dotted_divider(224)}
      <text x="24" y="250" class="eyebrow">#03 CODING HABITS</text>
      <text x="876" y="250" text-anchor="end" class="axis">IST · UTC+05:30</text>
      <text x="24" y="284" class="sec-disp">Activity &amp; Rhythm</text>
      <text x="876" y="284" text-anchor="end" class="muted">Hourly distribution from recent public events</text>
      {"".join(hour_bars)}
      <text x="24" y="482" class="tag-cap">COMMIT ACTIVITY BY DAY</text>
      {"".join(day_bars)}
      <text x="470" y="482" class="tag-cap">RECENT LANGUAGE FOCUS</text>
      {"".join(focus_bars)}
    """
    write_and_validate(out_dir, "telemetry-activity.svg", svg_shell(640, css, activity_inner))

    # ==========================================================================
    # CHAPTER 3: telemetry-calendar.svg (900 x 680)
    # ==========================================================================
    ring_r = 42
    circumference = 2 * math.pi * ring_r
    gauges = []
    for i, (label, val) in enumerate(scores):
        cx = 132 + i * 212
        cy = 326
        offset = circumference * (1 - val / 100.0)
        gauges.append(f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="#121226" stroke="#2c2c66" stroke-width="5.5"/>')
        gauges.append(
            f'<circle cx="{cx}" cy="{cy}" r="{ring_r}" fill="none" stroke="url(#gaugeGrad)" stroke-width="6" '
            f'stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        gauges.append(f'<text x="{cx}" y="{cy + 10}" text-anchor="middle" class="disp" font-size="30" font-weight="400" fill="#f2f2f2">{val}</text>')
        gauges.append(f'<text x="{cx}" y="{cy + 62}" text-anchor="middle" class="axis" font-size="10" letter-spacing="0.08em">{esc(label)}</text>')

    # 26-week 3D Cobalt & White Isometric Prism City
    weeks_26 = cal["weeks"][-26:]
    max_c = max(d["contributionCount"] for w in weeks_26 for d in w["contributionDays"]) or 1
    tile_x = 13.0
    tile_y = 2.8
    origin_x = 148.0
    origin_y = 504.0
    iso_elems = []
    for w_idx, week in enumerate(weeks_26):
        for d_idx, day in enumerate(week["contributionDays"]):
            cnt = day["contributionCount"]
            h = 3.5 if cnt == 0 else min(28.0, 6.0 + (cnt / max_c) * 22.0)
            cx = origin_x + (w_idx - d_idx) * tile_x
            cy = origin_y + (w_idx + d_idx) * tile_y
            top_col, left_col, right_col = iso_cobalt_colors(cnt, max_c)
            tx, ty = cx, cy - h
            top_pts = f"{tx:.1f},{ty - tile_y:.1f} {tx + tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {tx - tile_x:.1f},{ty:.1f}"
            left_pts = f"{tx - tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {cx:.1f},{cy + tile_y:.1f} {cx - tile_x:.1f},{cy:.1f}"
            right_pts = f"{tx + tile_x:.1f},{ty:.1f} {tx:.1f},{ty + tile_y:.1f} {cx:.1f},{cy + tile_y:.1f} {cx + tile_x:.1f},{cy:.1f}"
            iso_elems.append(f'<polygon points="{left_pts}" fill="{left_col}" stroke="#19192f" stroke-width="0.4"/>')
            iso_elems.append(f'<polygon points="{right_pts}" fill="{right_col}" stroke="#19192f" stroke-width="0.4"/>')
            iso_elems.append(f'<polygon points="{top_pts}" fill="{top_col}" stroke="#19192f" stroke-width="0.4"/>')

    recent_26_total = sum(d["contributionCount"] for w in weeks_26 for d in w["contributionDays"])

    # Most used languages stacked bar & legend (Hermes Klein-blue ramp)
    hermes_lang_palette = [
        "#0000f2",  # electric Klein blue
        "#3b4cff",  # bright cobalt-indigo
        "#6c7bff",  # luminous periwinkle
        "#a5b0ff",  # ice-lavender
        "#00f0ff",  # electric cyan accent
        "#f2f2f2",  # silver-white
        "#434385",  # muted indigo
    ]
    bar_x, bar_y, bar_total_w, bar_h = 24, 620, 852, 14
    cx_bar = bar_x
    lang_segs = []
    for i, (_, pct, _) in enumerate(top_langs):
        lcol = hermes_lang_palette[i % len(hermes_lang_palette)]
        seg_w = (bar_total_w - (cx_bar - bar_x)) if i == len(top_langs) - 1 else (pct / 100.0) * bar_total_w
        lang_segs.append(f'<rect x="{cx_bar:.2f}" y="{bar_y}" width="{max(2, seg_w):.2f}" height="{bar_h}" fill="{lcol}" stroke="#19192f" stroke-width="0.8"/>')
        cx_bar += seg_w
    lang_segs.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_total_w}" height="{bar_h}" fill="none" stroke="#0000f2" stroke-opacity="0.7" stroke-width="1"/>')

    legend_x_step = 852 / max(len(top_langs), 1)
    lang_legend = []
    for i, (lname, pct, _) in enumerate(top_langs):
        lcol = hermes_lang_palette[i % len(hermes_lang_palette)]
        lx = 24 + i * legend_x_step
        short = "Jupyter" if lname == "Jupyter Notebook" else lname
        lang_legend.append(f'<rect x="{lx:.1f}" y="650" width="8" height="8" fill="{lcol}" stroke="#2c2c66" stroke-width="0.6"/>')
        lang_legend.append(f'<text x="{lx + 13:.1f}" y="658" fill="#c9c9e2" font-size="11">{esc(short)} <tspan fill="#f2f2f2" class="mono" font-weight="600">{pct:.1f}%</tspan></text>')

    calendar_inner = f"""
      {plate_block(plate_right_b64, "// 01 · TELEMETRY · PERFORMANCE & CALENDAR", x=24, y=20, w=852, h=180)}
      <text x="24" y="228" class="eyebrow">#04 PAGESPEED INSIGHTS</text>
      <text x="876" y="228" text-anchor="end" class="axis">https://www.riturajthakur.me/</text>
      <text x="24" y="261" class="sec-disp">Site Performance</text>
      {"".join(gauges)}
      {dotted_divider(406)}
      <text x="24" y="429" class="eyebrow">#05 CONTRIBUTIONS &amp; LANGUAGES</text>
      <text x="876" y="429" text-anchor="end" class="axis">26-WEEK ISOMETRIC SNAPSHOT</text>
      <text x="24" y="460" class="sec-disp" font-size="26">3D Isometric Calendar</text>
      <g>{"".join(iso_elems)}</g>

      <g transform="translate(612, 448)">
        <rect x="0" y="0" width="264" height="142" fill="#121226" stroke="#0000f2" stroke-width="1.2"/>
        <rect x="0" y="0" width="264" height="3.5" fill="#0000f2"/>
        <text x="20" y="28" class="axis" letter-spacing="0.09em">CURRENT STREAK</text>
        <text x="20" y="60" class="disp" font-size="32" font-weight="400" fill="#f2f2f2">{streak} DAYS</text>
        <line x1="20" y1="74" x2="244" y2="74" stroke="#2c2c66" stroke-width="0.9"/>
        <text x="20" y="96" class="axis" letter-spacing="0.09em">PAST 26 WEEKS</text>
        <text x="20" y="114" class="mono" font-size="13.5" font-weight="600" fill="#8f9bff">{recent_26_total} <tspan fill="#9e9eb8" font-size="10.5" font-weight="400">CONTRIBS</tspan></text>
        <text x="148" y="96" class="axis" letter-spacing="0.09em">COMMITS (1Y)</text>
        <text x="148" y="114" class="mono" font-size="13.5" font-weight="600" fill="#f2f2f2">{total_commits}</text>
      </g>

      {"".join(lang_segs)}
      {"".join(lang_legend)}
      <text x="24" y="684" class="axis">// OFFICIAL REPOSITORY LANGUAGE BYTE DISTRIBUTION</text>
    """
    write_and_validate(out_dir, "telemetry-calendar.svg", svg_shell(700, css, calendar_inner))

    # ==========================================================================
    # CHAPTER 4: telemetry-work-header.svg (900x92) + 6 clickable card SVGs (444x184)
    # ==========================================================================
    work_header_inner = """
      <text x="24" y="34" class="eyebrow">#06 SELECTED WORK</text>
      <text x="876" y="34" text-anchor="end" class="axis">03 LIVE WEBSITES · 03 AI AGENTS</text>
      <text x="24" y="70" class="sec-disp" font-size="32">Featured Builds</text>
      <text x="876" y="68" text-anchor="end" fill="#8f9bff" font-size="10.2" font-weight="600" class="mono" letter-spacing="0.06em">CLICK ANY CARD TO OPEN LIVE SITE OR REPO ↗</text>
    """
    write_and_validate(out_dir, "telemetry-work-header.svg", svg_shell(92, css, work_header_inner))

    clickable_projects = [
        ("card-mindmetric.svg", "MindMetric", "LIVE SITE ↗", True,
         "Full-stack student mental health score web app (0–10)",
         "powered by a tuned scikit-learn Random Forest",
         "pipeline, FastAPI backend & Next.js frontend.",
         "Python · scikit-learn · FastAPI · Next.js",
         "mental-health-score-2-1zdy.onrender.com", "OPEN LIVE ↗"),
        ("card-lernova.svg", "Lernova Attendsheets", "LIVE SITE ↗", True,
         "Live multi-role academic attendance & anti-proxy QR",
         "website for teachers, students & admins with",
         "device approval, absence workflows & analytics.",
         "TypeScript · React · Web App · QR",
         "attendsheets-lernova.vercel.app", "OPEN LIVE ↗"),
        ("card-4ce.svg", "4CE Workbench", "AI AGENT ↗", False,
         "Sovereign on-premise multi-model agentic AI",
         "workbench with interactive Three.js GLSL halftone",
         "interface, drag/flip physics & Web Audio synthesis.",
         "Next.js 15 · Agentic AI · Three.js · GLSL",
         "github.com/riturajthakur1/4ce-dev", "VIEW REPO ↗"),
        ("card-trip-planner.svg", "Bespoke India AI Trip Planner", "AI AGENT ↗", False,
         "Stateful travel planning agent built with LangGraph,",
         "Instructor & Gemini — grounded strictly on a curated",
         "non-generic India catalog with zero hallucinations.",
         "Python · LangGraph · Gemini · Streamlit",
         "github.com/riturajthakur1/ai-trip-planner", "VIEW REPO ↗"),
        ("card-sarvam.svg", "Sarvam Coding Agents", "LIVE SITE ↗", True,
         "Live concept product & download website for",
         "Sarvam AI Coding Agents built with Astro,",
         "TypeScript & Tailwind CSS interactive islands.",
         "Astro · TypeScript · Tailwind · Web",
         "sarvam-coding-agents-concept.vercel.app", "OPEN LIVE ↗"),
        ("card-dental.svg", "Dental Clinic AI Call Agent", "VOICE AGENT ↗", False,
         "Voice AI reception & appointment booking agent",
         "built with n8n, local Faster-Whisper / Vapi.ai",
         "& automated Google Sheets / Excel slot scheduling.",
         "Python · n8n · Faster-Whisper · Vapi.ai",
         "github.com/riturajthakur1/dental-clinic-ai-call-agent", "VIEW REPO ↗"),
    ]

    CW, CH = 444, 184
    for fname, title, badge, is_live, l1, l2, l3, tags, url_note, cta in clickable_projects:
        bcol = "#0000f2" if is_live else "#2c2c66"
        bw_outer = "2.5" if is_live else "2"
        top_bar_h = "4" if is_live else "3.5"
        badge_w = 104 if len(badge) <= 11 else 114
        badge_bg = "#0000f2" if is_live else "#19192f"
        badge_bdr = "#0000f2" if is_live else "#6c7bff"
        badge_fg = "#ffffff" if is_live else "#8f9bff"
        live_dot = (
            f'<circle cx="{CW - badge_w - 6:.1f}" cy="31" r="3.4" fill="#39d353"/>'
            if is_live
            else f'<rect x="{CW - badge_w - 9:.1f}" y="27.8" width="6" height="6" fill="#6c7bff"/>'
        )
        title_size = "20.5" if len(title) > 22 else "23"
        card_svg = "\n".join([
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}">',
            f"<style>{css}</style>",
            f"<defs>{SHARED_DEFS}</defs>",
            f'<rect x="0" y="0" width="{CW}" height="{CH}" fill="#121226"/>',
            f'<rect x="2" y="2" width="{CW - 4}" height="{CH - 4}" filter="url(#grain)" opacity="0.036"/>',
            f'<rect x="1.25" y="1.25" width="{CW - 2.5}" height="{CH - 2.5}" fill="none" stroke="{bcol}" stroke-width="{bw_outer}"/>',
            f'<rect x="0" y="0" width="{CW}" height="{top_bar_h}" fill="#0000f2"/>',
            f'<text x="20" y="38" class="disp" font-size="{title_size}" font-weight="400" fill="#f2f2f2">{esc(title)}</text>',
            f'<rect x="{CW - badge_w - 18:.1f}" y="19" width="{badge_w}" height="24" fill="{badge_bg}" stroke="{badge_bdr}" stroke-width="1"/>',
            live_dot,
            f'<text x="{CW - badge_w / 2 - 13:.1f}" y="34.5" text-anchor="middle" fill="{badge_fg}" font-size="9.0" font-weight="600" class="mono" letter-spacing="0.05em">{esc(badge)}</text>',
            f'<text x="20" y="69" fill="#c9c9e2" font-size="12.2">{esc(l1)}</text>',
            f'<text x="20" y="88" fill="#c9c9e2" font-size="12.2">{esc(l2)}</text>',
            f'<text x="20" y="107" fill="#c9c9e2" font-size="12.2">{esc(l3)}</text>',
            f'<line x1="20" y1="126" x2="{CW - 20}" y2="126" stroke="#2c2c66" stroke-width="0.9"/>',
            f'<text x="20" y="147" fill="#8f9bff" font-size="10.4" class="mono">{esc(tags)}</text>',
            f'<text x="20" y="167" fill="#7c7ca6" font-size="9.2" class="mono">{esc(url_note)}</text>',
            f'<text x="{CW - 20}" y="167" text-anchor="end" fill="{"#00f0ff" if is_live else "#8f9bff"}" font-size="9.2" font-weight="600" class="mono" letter-spacing="0.06em">{esc(cta)}</text>',
            "</svg>",
        ])
        write_and_validate(out_dir, fname, card_svg)

    # ==========================================================================
    # CHAPTER 5: telemetry-stack.svg (900 x 540)
    # ==========================================================================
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
            ("Tailwind CSS", "#38bdf8"),
        ]),
        ("AUTOMATION & INFRA", [
            ("n8n", "#ff3df0"),
            ("MongoDB", "#6c7bff"),
            ("Git", "#f2f2f2"),
            ("GitHub Actions", "#0000f2"),
            ("Vercel", "#f2f2f2"),
            ("Render", "#00f0ff"),
        ]),
    ]

    stack_parts = []
    for g_idx, (gname, items) in enumerate(tech_groups):
        gy = 98 + g_idx * 68
        stack_parts.append(f'<text x="24" y="{gy}" class="tag-cap">{esc(gname)}</text>')
        gap = 10
        raw_weights = [len(label) + 4.8 for label, _ in items]
        total_wt = sum(raw_weights)
        usable_w = 852 - gap * (len(items) - 1)
        px = 24.0
        for item_i, (label, sq_col) in enumerate(items):
            pw = (876.0 - px) if item_i == len(items) - 1 else round(usable_w * (raw_weights[item_i] / total_wt), 1)
            py = gy + 10
            stack_parts.append(f'<rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="32" fill="#121226" stroke="#2c2c66" stroke-width="1"/>')
            stack_parts.append(f'<rect x="{px + 12.0:.1f}" y="{py + 12}" width="8" height="8" fill="{sq_col}"/>')
            stack_parts.append(f'<text x="{px + 27.0:.1f}" y="{py + 20.5}" fill="#f2f2f2" font-size="12.2" font-weight="500">{esc(label)}</text>')
            px += pw + gap

    oss_grid = [
        ("openfoodfacts/openfoodfacts-explorer", "#ff3df0", "SVELTE"),
        ("holoviz/panel", "#00f0ff", "PYTHON"),
        ("openfoodfacts/openfoodfacts-python", "#6c7bff", "SDK"),
        ("WikiEducationFoundation/WikiEduDashboard", "#f2f2f2", "RUBY"),
    ]
    oss_parts = []
    for idx, (rname, sq_col, rtag) in enumerate(oss_grid):
        col = idx % 2
        row = idx // 2
        ox = 24 + col * (418 + 16)
        oy = 368 + row * 48
        oss_parts.append(f'<rect x="{ox}" y="{oy}" width="418" height="38" fill="#121226" stroke="#2c2c66" stroke-width="1"/>')
        oss_parts.append(f'<rect x="{ox + 14}" y="{oy + 15}" width="8" height="8" fill="{sq_col}"/>')
        oss_parts.append(f'<text x="{ox + 30}" y="{oy + 23.5}" fill="#f2f2f2" font-size="11.2" class="mono">{esc(rname)}</text>')
        oss_parts.append(f'<text x="{ox + 402}" y="{oy + 23}" text-anchor="end" fill="#8f9bff" font-size="9.5" class="mono">{esc(rtag)}</text>')

    pills = [
        ("1ST PLACE · COLLEGE SIH", "#0000f2", "#0000f2", "#ffffff", 24, 274),
        ("TOOLS & AUTOMATION · 4CE", "#121226", "#6c7bff", "#f2f2f2", 314, 272),
        ("ACTIVE OSS CONTRIBUTOR", "#121226", "#2c2c66", "#c9c9e2", 602, 274),
    ]
    pill_parts = []
    for label, bg, bdr, fg, px, pw in pills:
        pill_parts.append(f'<rect x="{px}" y="472" width="{pw}" height="32" fill="{bg}" stroke="{bdr}" stroke-width="1"/>')
        pill_parts.append(f'<text x="{px + pw / 2:.1f}" y="492" text-anchor="middle" fill="{fg}" font-size="10.2" font-weight="600" class="mono" letter-spacing="0.08em">{esc(label)}</text>')

    stack_inner = f"""
      <text x="24" y="32" class="eyebrow">#07 TECH STACK</text>
      <text x="876" y="32" text-anchor="end" class="axis">18 CORE TECHNOLOGIES</text>
      <text x="24" y="66" class="sec-disp" font-size="30">Tools &amp; Stack</text>
      {"".join(stack_parts)}
      {dotted_divider(296)}
      <text x="24" y="322" class="eyebrow">#08 OPEN SOURCE &amp; HIGHLIGHTS</text>
      <text x="24" y="352" class="sec-disp" font-size="26">Open Source &amp; Milestones</text>
      {"".join(oss_parts)}
      {"".join(pill_parts)}
      <text x="24" y="524" class="axis">// SNAPSHOT @RITURAJTHAKUR1 · AUTO-REFRESHED EVERY 12H VIA GITHUB ACTIONS</text>
    """
    write_and_validate(out_dir, "telemetry-stack.svg", svg_shell(540, css, stack_inner, watermark="RITURAJ · TELEMETRY", wm_size=92, wm_y=516))


def main():
    parser = argparse.ArgumentParser(description="Generate full-width Hermes-styled GitHub Telemetry chapters.")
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
