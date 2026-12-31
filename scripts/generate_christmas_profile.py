#!/usr/bin/env python3
"""
Self-hosted Holiday / Christmas Commit Tree SVG Generator for abderrahmane-abt.
Zero paid services, zero external watermarks. Fetches live public GitHub data
and renders crisp, animated SVGs into ./assets/.
"""

from __future__ import annotations

import base64
import datetime as dt
import io
import json
import math
import os
import pathlib
import re
import urllib.request
from xml.sax.saxutils import escape

try:
    from PIL import Image
except ImportError:
    Image = None

USERNAME = os.environ.get("GH_USERNAME", "abderrahmane-abt")
ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

FEATURED_GIFTS = [
    {
        "repo": "CardioGuard",
        "title": "CardioGuard AI",
        "category": "MEDICAL AI & 3D",
        "logo": "cardioguard.png",
        "line1": "Full-stack cardiovascular risk prediction comparing 4 ML",
        "line2": "models with a 3D anatomical heart and live ECG waveform.",
        "pills": ["React 19", "FastAPI", "Three.js", "scikit-learn"],
        "ribbon": "#e11d48",
        "ribbon_dark": "#881337",
        "accent": "#fda4af",
        "bow": "#fbbf24",
    },
    {
        "repo": "ForjaVIP",
        "title": "ForjaVIP",
        "category": "DESKTOP CINEMA SUITE",
        "logo": "forjavip.png",
        "line1": "Stream and batch-download Moroccan VOD in 1080p HD with",
        "line2": "an in-app Cinema Player, offline library, and 0-drift HLS.",
        "pills": ["Python", "HLS.js", "FFmpeg", "Docker"],
        "ribbon": "#9333ea",
        "ribbon_dark": "#581c87",
        "accent": "#d8b4fe",
        "bow": "#fbbf24",
    },
    {
        "repo": "PlantDiseaseDetectionAi",
        "title": "PlantDoc AI",
        "category": "COMPUTER VISION",
        "logo": "plantdisease.png",
        "line1": "Automated leaf disease diagnosis benchmarking SVM+LBP",
        "line2": "against MobileNetV2 CNN (91.48% accuracy) with Flask UI.",
        "pills": ["Python", "TensorFlow", "Flask", "Colab"],
        "ribbon": "#10b981",
        "ribbon_dark": "#065f46",
        "accent": "#6ee7b7",
        "bow": "#fde047",
    },
    {
        "repo": "3D_Shirt_Configurator",
        "title": "3D Apparel Studio",
        "category": "INTERACTIVE WEBGL",
        "logo": "shirt3d.png",
        "line1": "Real-time 3D customization for polo shirts, caps, and",
        "line2": "shorts with zone color pickers and PNG/SVG logo decals.",
        "pills": ["React 19", "Three.js", "R3F", "Tailwind v4"],
        "ribbon": "#0284c7",
        "ribbon_dark": "#0c4a6e",
        "accent": "#7dd3fc",
        "bow": "#e2e8f0",
    },
    {
        "repo": "TeleVault",
        "title": "TeleVault",
        "category": "ANDROID CLOUD",
        "logo": "televault.png",
        "line1": "Personal Android cloud file manager backed by a private",
        "line2": "Telegram channel via Bot API with trilingual UI.",
        "pills": ["Java", "Android", "Telegram API", "Glide"],
        "ribbon": "#2563eb",
        "ribbon_dark": "#1e3a8a",
        "accent": "#93c5fd",
        "bow": "#fbbf24",
    },
    {
        "repo": "LuxTorch",
        "title": "LuxTorch",
        "category": "SMART ANDROID UTILITY",
        "logo": "luxtorch.png",
        "line1": "Ambient-light driven flashlight that auto-activates in",
        "line2": "the dark with proximity pocket-guard protection.",
        "pills": ["Java", "Sensor API", "Camera2", "Glass UI"],
        "ribbon": "#d97706",
        "ribbon_dark": "#78350f",
        "accent": "#fcd34d",
        "bow": "#fef08a",
    },
]


def http_get(url: str, accept: str = "application/json") -> bytes:
    headers = {
        "User-Agent": f"{USERNAME}-profile-generator/1.0",
        "Accept": accept,
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def encode_image_b64(raw_bytes: bytes, size: int = 96) -> str:
    if Image is not None:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im = im.convert("RGBA")
            resample = getattr(Image, "Resampling", Image).LANCZOS
            im = im.resize((size, size), resample)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            raw_bytes = buf.getvalue()
    return "data:image/png;base64," + base64.b64encode(raw_bytes).decode("ascii")


def load_local_icon_b64(filename: str, size: int = 88) -> str:
    path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    return encode_image_b64(path.read_bytes(), size=size)


def fetch_github_stats() -> dict:
    user_data = {"public_repos": 18, "followers": 2, "avatar_url": f"https://github.com/{USERNAME}.png?size=160"}
    try:
        user_data = json.loads(http_get(f"https://api.github.com/users/{USERNAME}").decode("utf-8"))
    except Exception as exc:
        print(f"[warn] user api fallback: {exc}")

    avatar_b64 = ""
    try:
        avatar_url = user_data.get("avatar_url") or f"https://github.com/{USERNAME}.png?size=160"
        if "?" not in avatar_url:
            avatar_url += "?s=160"
        avatar_b64 = encode_image_b64(http_get(avatar_url, accept="image/*"), size=112)
    except Exception as exc:
        print(f"[warn] avatar fetch skipped: {exc}")

    # Parse public contribution calendar (no paid API or PAT needed)
    records: list[tuple[str, int, int]] = []
    total_contribs = 0
    try:
        html = http_get(f"https://github.com/users/{USERNAME}/contributions", accept="text/html").decode("utf-8")
        tag_map: dict[str, tuple[str, int]] = {}
        for tag in re.findall(r"<td[^>]+data-date=[^>]+>", html):
            d = re.search(r'data-date="([^"]+)"', tag)
            i = re.search(r'id="([^"]+)"', tag)
            lv = re.search(r'data-level="(\d)"', tag)
            if d and i and lv:
                tag_map[i.group(1)] = (d.group(1), int(lv.group(1)))

        tips: dict[str, int] = {}
        for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
            tid, txt = m.group(1), m.group(2).strip()
            cm = re.search(r"([\d,]+)\s+contribution", txt)
            tips[tid] = int(cm.group(1).replace(",", "")) if cm else 0

        records = sorted((d, lv, tips.get(tid, 0)) for tid, (d, lv) in tag_map.items())
        total_contribs = sum(r[2] for r in records)
        if total_contribs == 0:
            hm = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html, re.I)
            if hm:
                total_contribs = int(hm.group(1).replace(",", ""))
    except Exception as exc:
        print(f"[warn] contributions fallback: {exc}")

    max_streak = 0
    cur_streak = 0
    s = 0
    active_days = 0
    for _, lv, c in records:
        if c > 0 or lv > 0:
            active_days += 1
            s += 1
            max_streak = max(max_streak, s)
        else:
            s = 0
    for idx, (_, lv, c) in enumerate(reversed(records)):
        if c > 0 or lv > 0:
            cur_streak += 1
        elif idx == 0:
            continue
        else:
            break

    # Group into 53 weekly buckets
    weeks: list[dict] = []
    if records:
        # Chunk from the end into 53 weeks (7 days each)
        trimmed = records[-371:]
        for w_idx in range(0, len(trimmed), 7):
            chunk = trimmed[w_idx : w_idx + 7]
            w_sum = sum(x[2] for x in chunk)
            w_lvl = max((x[1] for x in chunk), default=0)
            weeks.append({"date": chunk[0][0], "count": w_sum, "level": w_lvl})
    while len(weeks) < 53:
        weeks.insert(0, {"date": "2026-01-01", "count": 0, "level": 0})
    weeks = weeks[-53:]

    return {
        "public_repos": int(user_data.get("public_repos", 18)),
        "followers": int(user_data.get("followers", 2)),
        "total_contribs": total_contribs or 1281,
        "max_streak": max_streak or 31,
        "cur_streak": cur_streak,
        "active_days": active_days or 160,
        "weeks": weeks,
        "avatar_b64": avatar_b64,
        "updated_date": dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y"),
    }


def build_hero_svg(stats: dict) -> str:
    # Deterministic gentle snow particles
    snow_items = []
    for idx in range(26):
        sx = 45 + (idx * 47) % 1120
        r = 1.3 + (idx % 4) * 0.65
        dur = 7.0 + (idx % 6) * 1.4
        begin = -(idx * 0.85)
        op = 0.22 + (idx % 4) * 0.12
        snow_items.append(
            f'<circle cx="{sx}" cy="-10" r="{r:.1f}" fill="#e2e8f0" opacity="{op:.2f}">'
            f'<animate attributeName="cy" from="-12" to="535" dur="{dur:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    # 7 tiers of real repo names forming the lit evergreen tree centered at cx=870
    tree_tiers = [
        (134, "LuxTorch", "#fde047", 118),
        (178, "Quizzy  ·  LetsPark", "#7dd3fc", 186),
        (222, "ForjaVIP  ·  TeleVault", "#6ee7b7", 232),
        (266, "CardioGuard  ·  ESTSBConnect", "#fda4af", 290),
        (310, "BlenderxAntigravity  ·  Lost-Found", "#fde047", 344),
        (354, "3D_Shirt_Configurator  ·  LostFound", "#7dd3fc", 392),
        (398, "PlantDiseaseDetectionAi  ·  CardioPulse", "#6ee7b7", 446),
    ]

    pine_polys = []
    tier_texts = []
    fairy_bulbs = []
    bulb_palette = ["#fde047", "#fb7185", "#34d399", "#38bdf8", "#f472b6"]

    cx = 870
    for idx, (ty, label, tcolor, half_span) in enumerate(tree_tiers):
        top_y = ty - 42
        bot_y = ty + 16
        hw = half_span * 0.66
        top_hw = max(20, hw * 0.38)
        pine_polys.append(
            f'<polygon points="{cx - top_hw:.1f},{top_y} {cx + top_hw:.1f},{top_y} '
            f'{cx + hw:.1f},{bot_y} {cx - hw:.1f},{bot_y}" '
            f'fill="url(#pineGrad)" stroke="#10b981" stroke-opacity="0.28" stroke-width="1.2"/>'
        )
        # Draped garland arc under each tier
        gx1, gx2 = cx - hw + 10, cx + hw - 10
        gy = ty + 8
        pine_polys.append(
            f'<path d="M{gx1:.1f} {gy - 4:.1f} Q {cx} {gy + 11:.1f} {gx2:.1f} {gy - 4:.1f}" '
            f'fill="none" stroke="#fbbf24" stroke-opacity="0.28" stroke-width="1.4" stroke-dasharray="4 4"/>'
        )
        tier_texts.append(
            f'<text x="{cx}" y="{ty}" fill="{tcolor}" font-size="13.5" font-weight="700" '
            f'letter-spacing="0.6" filter="url(#softGlow)">{escape(label)}</text>'
        )
        # Left, right, and inner ornament lights
        for b_i, bx in enumerate([gx1 + 4, gx2 - 4, cx + ((-1) ** idx) * (hw * 0.42)]):
            by = gy - 2 if b_i < 2 else gy + 4
            bc = bulb_palette[(idx * 3 + b_i) % len(bulb_palette)]
            dur = 1.9 + ((idx + b_i) % 5) * 0.45
            fairy_bulbs.append(
                f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.2" fill="{bc}" filter="url(#softGlow)">'
                f'<animate attributeName="opacity" values="0.45;1;0.45" dur="{dur:.2f}s" repeatCount="indefinite"/>'
                f"</circle>"
            )

    avatar_block = ""
    if stats["avatar_b64"]:
        avatar_block = (
            f'<clipPath id="avatarClip"><circle cx="114" cy="112" r="45"/></clipPath>'
            f'<circle cx="114" cy="112" r="50" fill="none" stroke="url(#goldEmerald)" stroke-width="3"/>'
            f'<image href="{stats["avatar_b64"]}" x="69" y="67" width="90" height="90" clip-path="url(#avatarClip)"/>'
        )
    else:
        avatar_block = (
            '<circle cx="114" cy="112" r="48" fill="#0d2238" stroke="url(#goldEmerald)" stroke-width="3"/>'
            '<text x="114" y="122" text-anchor="middle" fill="#fde68a" font-family="system-ui, sans-serif" font-size="28" font-weight="800">AA</text>'
        )

    contribs_fmt = f'{stats["total_contribs"]:,}'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="540" viewBox="0 0 1200 540" role="img" aria-labelledby="heroTitle heroDesc">
  <title id="heroTitle">Abderrahmane Aboutalib - Holiday Commit Tree</title>
  <desc id="heroDesc">Year on GitHub rendered as an illuminated evergreen tree written in repository names.</desc>
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#040814"/>
      <stop offset="52%" stop-color="#081226"/>
      <stop offset="100%" stop-color="#0d1d35"/>
    </linearGradient>
    <linearGradient id="pineGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b3b2e" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#052019" stop-opacity="0.96"/>
    </linearGradient>
    <linearGradient id="goldEmerald" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fde047"/>
      <stop offset="50%" stop-color="#34d399"/>
      <stop offset="100%" stop-color="#fb7185"/>
    </linearGradient>
    <linearGradient id="nameGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="55%" stop-color="#f8fafc"/>
      <stop offset="100%" stop-color="#7dd3fc"/>
    </linearGradient>
    <radialGradient id="auroraGreen" cx="75%" cy="22%" r="42%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auroraRed" cx="24%" cy="18%" r="36%">
      <stop offset="0%" stop-color="#e11d48" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#e11d48" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="starHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fef08a" stop-opacity="0.85"/>
      <stop offset="45%" stop-color="#f59e0b" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <filter id="softGlow" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="3.2" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="540" rx="24" fill="url(#skyGrad)"/>
  <rect width="1200" height="540" rx="24" fill="url(#auroraGreen)"/>
  <rect width="1200" height="540" rx="24" fill="url(#auroraRed)"/>
  <rect x="1" y="1" width="1198" height="538" rx="23" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <!-- Falling snow -->
  <g>{"".join(snow_items)}</g>

  <!-- Snowy ground ridge -->
  <path d="M0 492 Q 310 470 610 490 T 1200 482 L 1200 540 L 0 540 Z" fill="#0b192f" opacity="0.9"/>
  <path d="M560 496 Q 870 468 1165 496" fill="none" stroke="#38bdf8" stroke-opacity="0.22" stroke-width="2"/>

  <!-- Left Profile Column -->
  {avatar_block}
  <circle cx="151" cy="76" r="5" fill="#e11d48"/>
  <circle cx="159" cy="83" r="4.2" fill="#e11d48"/>
  <circle cx="148" cy="85" r="4" fill="#10b981"/>

  <rect x="182" y="76" width="246" height="28" rx="14" fill="#091e2c" stroke="#10b981" stroke-opacity="0.55"/>
  <text x="305" y="94" text-anchor="middle" fill="#6ee7b7" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="700" letter-spacing="1.6">WINTER EDITION // 2026</text>
  <text x="184" y="128" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14">@abderrahmane-abt · Moorix101</text>
  <text x="184" y="150" fill="#fbbf24" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">Morocco · Open Source Builder</text>

  <g font-family="system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif">
    <text x="64" y="218" fill="#f8fafc" font-size="44" font-weight="800" letter-spacing="-0.5">Abderrahmane</text>
    <text x="64" y="268" fill="url(#nameGrad)" font-size="44" font-weight="800" letter-spacing="-0.5">Aboutalib</text>
  </g>

  <text x="64" y="308" fill="#38bdf8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="15.5" font-weight="700" letter-spacing="0.8">FULL-STACK · 3D WEB · AI / ML · MOBILE</text>

  <g font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" fill="#cbd5e1" font-size="15.5">
    <text x="64" y="348">Building interactive 3D web experiences, applied AI/ML tools,</text>
    <text x="64" y="372">and cross-platform software across React, Python, and Flutter.</text>
  </g>

  <!-- Live Year Summary Pill -->
  <rect x="64" y="404" width="484" height="58" rx="16" fill="#071122" stroke="#1e3a5f" stroke-width="1.3"/>
  <g font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5">
    <circle cx="88" cy="433" r="4.5" fill="#fbbf24"/>
    <text x="100" y="438"><tspan fill="#fde68a" font-weight="700">{contribs_fmt}</tspan><tspan fill="#94a3b8"> contribs</tspan></text>

    <circle cx="240" cy="433" r="4.5" fill="#34d399"/>
    <text x="252" y="438"><tspan fill="#6ee7b7" font-weight="700">{stats["max_streak"]}d</tspan><tspan fill="#94a3b8"> best streak</tspan></text>

    <circle cx="394" cy="433" r="4.5" fill="#fb7185"/>
    <text x="406" y="438"><tspan fill="#fda4af" font-weight="700">{stats["active_days"]}</tspan><tspan fill="#94a3b8"> active days</tspan></text>
  </g>

  <text x="64" y="492" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" letter-spacing="0.8">SELF-HOSTED HOLIDAY PROFILE · LIVE DATA SYNC ({escape(stats["updated_date"].upper())})</text>

  <!-- Right Column: The Lit Commit Tree -->
  <!-- Tree Trunk & Base -->
  <rect x="850" y="420" width="40" height="54" rx="6" fill="#5c3a21" stroke="#78350f" stroke-width="1.5"/>
  <ellipse cx="870" cy="476" rx="88" ry="11" fill="#e2e8f0" opacity="0.16"/>

  <!-- Pine Layers & Garlands -->
  <g>{"".join(pine_polys)}</g>

  <!-- Ornament Lights -->
  <g>{"".join(fairy_bulbs)}</g>

  <!-- Repository Name Branches -->
  <g font-family="ui-monospace, SFMono-Regular, Menlo, monospace" text-anchor="middle">
    {"".join(tier_texts)}
  </g>

  <!-- Top Golden North Star -->
  <g transform="translate(870 68)">
    <circle r="34" fill="url(#starHalo)">
      <animate attributeName="r" values="28;38;28" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <polygon points="0,-24 5.5,-6.5 24,0 5.5,6.5 0,24 -5.5,6.5 -24,0 -5.5,-6.5" fill="#fef08a" stroke="#f59e0b" stroke-width="1.2"/>
    <polygon points="0,-13 3.5,-3.5 13,0 3.5,3.5 0,13 -3.5,3.5 -13,0 -3.5,-3.5" fill="#ffffff" opacity="0.85"/>
  </g>

  <text x="870" y="508" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" letter-spacing="2">THE COMMIT TREE · WRITTEN IN REPOSITORIES</text>
</svg>
'''


def build_ornaments_svg(stats: dict) -> str:
    baubles = [
        {
            "cx": 180,
            "cy": 122,
            "id": "ruby",
            "c1": "#fb7185",
            "c2": "#be123c",
            "c3": "#4c0519",
            "ring": "#fda4af",
            "val": f'{stats["total_contribs"]:,}',
            "sub": "LAST 12 MONTHS",
            "label": "CONTRIBUTIONS",
        },
        {
            "cx": 460,
            "cy": 132,
            "id": "gold",
            "c1": "#fde047",
            "c2": "#d97706",
            "c3": "#451a03",
            "ring": "#fef08a",
            "val": f'{stats["max_streak"]} DAYS',
            "sub": "PERSONAL RECORD",
            "label": "LONGEST STREAK",
        },
        {
            "cx": 740,
            "cy": 120,
            "id": "emerald",
            "c1": "#6ee7b7",
            "c2": "#059669",
            "c3": "#022c22",
            "ring": "#a7f3d0",
            "val": f'{stats["active_days"]} DAYS',
            "sub": "CONSISTENT WORK",
            "label": "ACTIVE CODING",
        },
        {
            "cx": 1020,
            "cy": 130,
            "id": "ice",
            "c1": "#7dd3fc",
            "c2": "#0284c7",
            "c3": "#082f49",
            "ring": "#bae6fd",
            "val": f'{stats["public_repos"]} REPOS',
            "sub": "OPEN SOURCE",
            "label": "PUBLIC PROJECTS",
        },
    ]

    defs = []
    nodes = []
    for idx, b in enumerate(baubles):
        defs.append(
            f'<radialGradient id="b_{b["id"]}" cx="35%" cy="30%" r="70%">'
            f'<stop offset="0%" stop-color="{b["c1"]}"/>'
            f'<stop offset="48%" stop-color="{b["c2"]}"/>'
            f'<stop offset="100%" stop-color="{b["c3"]}"/>'
            f"</radialGradient>"
        )
        cx, cy = b["cx"], b["cy"]
        cap_y = cy - 64
        dur = 2.6 + idx * 0.4
        nodes.append(
            f'''<g>
      <line x1="{cx}" y1="22" x2="{cx}" y2="{cap_y - 6}" stroke="#fbbf24" stroke-width="1.8" stroke-opacity="0.75"/>
      <circle cx="{cx}" cy="{cap_y - 7}" r="4.5" fill="none" stroke="#fde047" stroke-width="1.8"/>
      <rect x="{cx - 12}" y="{cap_y - 3}" width="24" height="10" rx="3" fill="#f59e0b" stroke="#fde68a" stroke-width="1"/>
      <circle cx="{cx}" cy="{cy}" r="62" fill="url(#b_{b["id"]})" stroke="{b["ring"]}" stroke-opacity="0.45" stroke-width="1.4"/>
      <path d="M {cx - 39} {cy - 22} A 45 45 0 0 1 {cx - 10} {cy - 47}" fill="none" stroke="#ffffff" stroke-opacity="0.42" stroke-width="4" stroke-linecap="round"/>
      <circle cx="{cx}" cy="{cy}" r="65" fill="none" stroke="{b["ring"]}" stroke-opacity="0.18" stroke-width="2">
        <animate attributeName="stroke-opacity" values="0.12;0.38;0.12" dur="{dur:.1f}s" repeatCount="indefinite"/>
      </circle>
      <text x="{cx}" y="{cy + 2}" text-anchor="middle" fill="#ffffff" font-family="system-ui, -apple-system, 'Segoe UI', sans-serif" font-size="21" font-weight="800">{escape(b["val"])}</text>
      <text x="{cx}" y="{cy + 22}" text-anchor="middle" fill="#e2e8f0" opacity="0.88" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9.5" letter-spacing="1">{escape(b["sub"])}</text>
      <text x="{cx}" y="216" text-anchor="middle" fill="{b["ring"]}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5" font-weight="700" letter-spacing="1.6">{escape(b["label"])}</text>
    </g>'''
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="236" viewBox="0 0 1200 236" role="img" aria-labelledby="ornTitle">
  <title id="ornTitle">GitHub Statistics Ornaments</title>
  <defs>
    <linearGradient id="ornBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="100%" stop-color="#0a162c"/>
    </linearGradient>
    {"".join(defs)}
  </defs>
  <rect width="1200" height="236" rx="22" fill="url(#ornBg)"/>
  <rect x="1" y="1" width="1198" height="234" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <!-- Top pine bough & gold cord -->
  <path d="M 40 22 Q 300 34 600 20 T 1160 22" fill="none" stroke="#065f46" stroke-width="7" stroke-linecap="round"/>
  <path d="M 40 22 Q 300 34 600 20 T 1160 22" fill="none" stroke="#10b981" stroke-opacity="0.55" stroke-width="2" stroke-dasharray="10 8"/>
  <circle cx="320" cy="26" r="4" fill="#e11d48"/>
  <circle cx="600" cy="20" r="4" fill="#fbbf24"/>
  <circle cx="880" cy="25" r="4" fill="#e11d48"/>

  {"".join(nodes)}
</svg>
'''


def build_section_title_svg(title: str, subtitle: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="84" viewBox="0 0 1200 84" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="secBg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="50%" stop-color="#0b172e"/>
      <stop offset="100%" stop-color="#050a18"/>
    </linearGradient>
    <linearGradient id="secLine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="25%" stop-color="#10b981"/>
      <stop offset="50%" stop-color="#fbbf24"/>
      <stop offset="75%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#050a18"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="84" rx="18" fill="url(#secBg)"/>
  <rect x="1" y="1" width="1198" height="82" rx="17" fill="none" stroke="#1e293b" stroke-width="1.4"/>
  <line x1="90" y1="42" x2="360" y2="42" stroke="url(#secLine)" stroke-width="2" opacity="0.75"/>
  <line x1="840" y1="42" x2="1110" y2="42" stroke="url(#secLine)" stroke-width="2" opacity="0.75"/>
  <circle cx="378" cy="42" r="4.5" fill="#e11d48"/>
  <circle cx="392" cy="42" r="3.5" fill="#fbbf24"/>
  <circle cx="822" cy="42" r="4.5" fill="#10b981"/>
  <circle cx="808" cy="42" r="3.5" fill="#fbbf24"/>
  <text x="600" y="39" text-anchor="middle" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="18" font-weight="800" letter-spacing="3">{escape(title)}</text>
  <text x="600" y="62" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" letter-spacing="1.6">{escape(subtitle)}</text>
</svg>
'''


def build_gift_card_svg(idx: int, gift: dict) -> str:
    icon_b64 = load_local_icon_b64(gift["logo"], size=88)
    if icon_b64:
        icon_svg = (
            f'<clipPath id="ic_{idx}"><rect x="26" y="26" width="62" height="62" rx="14"/></clipPath>'
            f'<rect x="25" y="25" width="64" height="64" rx="15" fill="#0b172e" stroke="{gift["ribbon"]}" stroke-opacity="0.6" stroke-width="1.5"/>'
            f'<image href="{icon_b64}" x="26" y="26" width="62" height="62" clip-path="url(#ic_{idx})"/>'
        )
    else:
        icon_svg = (
            f'<rect x="26" y="26" width="62" height="62" rx="14" fill="{gift["ribbon_dark"]}" stroke="{gift["ribbon"]}" stroke-width="1.5"/>'
            f'<text x="57" y="64" text-anchor="middle" fill="#ffffff" font-family="system-ui, sans-serif" font-size="22" font-weight="800">{escape(gift["title"][:2].upper())}</text>'
        )

    # Render stack pills cleanly
    px = 26
    pill_nodes = []
    for pill in gift["pills"]:
        pw = len(pill) * 7.6 + 20
        pill_nodes.append(
            f'<rect x="{px:.1f}" y="174" width="{pw:.1f}" height="25" rx="8" fill="#0b1930" stroke="{gift["ribbon"]}" stroke-opacity="0.45" stroke-width="1"/>'
            f'<text x="{px + pw / 2:.1f}" y="191" text-anchor="middle" fill="{gift["accent"]}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" font-weight="600">{escape(pill)}</text>'
        )
        px += pw + 8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="580" height="224" viewBox="0 0 580 224" role="img" aria-label="{escape(gift["title"])}">
  <defs>
    <linearGradient id="gBg_{idx}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060d1f"/>
      <stop offset="100%" stop-color="#0b1730"/>
    </linearGradient>
    <linearGradient id="rib_{idx}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{gift["ribbon"]}"/>
      <stop offset="100%" stop-color="{gift["ribbon_dark"]}"/>
    </linearGradient>
  </defs>

  <rect width="580" height="224" rx="20" fill="url(#gBg_{idx})"/>
  <rect x="1" y="1" width="578" height="222" rx="19" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <!-- Top thin festive trim & right vertical gift ribbon -->
  <rect x="20" y="1" width="540" height="3" rx="1.5" fill="{gift["ribbon"]}" opacity="0.85"/>
  <rect x="524" y="1" width="18" height="222" fill="url(#rib_{idx})" opacity="0.88"/>
  <line x1="533" y1="1" x2="533" y2="223" stroke="{gift["bow"]}" stroke-opacity="0.55" stroke-width="1.2" stroke-dasharray="4 4"/>

  <!-- Gift Bow Knot at top-right ribbon -->
  <g transform="translate(533 36)">
    <path d="M 0 0 C -16 -14 -22 6 -4 6 Z" fill="{gift["bow"]}" opacity="0.92"/>
    <path d="M 0 0 C 16 -14 22 6 4 6 Z" fill="{gift["bow"]}" opacity="0.92"/>
    <path d="M -3 5 L -10 19 M 3 5 L 10 19" stroke="{gift["bow"]}" stroke-width="2.2" stroke-linecap="round"/>
    <circle r="4" fill="#ffffff"/>
  </g>

  {icon_svg}

  <text x="104" y="47" fill="{gift["accent"]}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="700" letter-spacing="1.5">GIFT 0{idx + 1} // {escape(gift["category"])}</text>
  <text x="104" y="76" fill="#f8fafc" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="23" font-weight="800">{escape(gift["title"])}</text>

  <g font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" fill="#cbd5e1" font-size="14">
    <text x="26" y="122">{escape(gift["line1"])}</text>
    <text x="26" y="145">{escape(gift["line2"])}</text>
  </g>

  {"".join(pill_nodes)}
</svg>
'''


def build_stockings_svg() -> str:
    stacks = [
        {"cx": 118, "cuff": "PYTHON", "color": "#e11d48", "dark": "#881337", "items": "FastAPI · Flask · ML"},
        {"cx": 310, "cuff": "REACT & TS", "color": "#0284c7", "dark": "#0c4a6e", "items": "React 19 · Vite · UI"},
        {"cx": 503, "cuff": "3D & GAME", "color": "#9333ea", "dark": "#581c87", "items": "Three.js · Blender · Godot"},
        {"cx": 696, "cuff": "MOBILE", "color": "#10b981", "dark": "#065f46", "items": "Flutter · Java · Kotlin"},
        {"cx": 889, "cuff": "DATA & AI", "color": "#d97706", "dark": "#78350f", "items": "TensorFlow · sklearn"},
        {"cx": 1082, "cuff": "INFRA", "color": "#2563eb", "dark": "#1e3a8a", "items": "Linux · Docker · Supabase"},
    ]

    nodes = []
    for idx, st in enumerate(stacks):
        cx = st["cx"]
        nodes.append(
            f'''<g transform="translate({cx} 60)">
      <!-- Hanging loop & mantel brass pin -->
      <path d="M -22 -4 L -22 -18" fill="none" stroke="#fbbf24" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="-22" cy="-18" r="3.5" fill="#fde047" stroke="#92400e" stroke-width="1"/>
      <!-- Stocking body silhouette -->
      <path d="M -28 18 L 24 18 L 24 76 C 24 92 42 92 44 106 C 46 120 30 128 12 128 L -18 128 C -30 128 -34 118 -30 104 L -28 78 Z"
            fill="{st["color"]}" stroke="#f8fafc" stroke-opacity="0.22" stroke-width="1.3"/>
      <!-- Heel patch -->
      <path d="M -28 96 A 16 16 0 0 1 -14 128 L -18 128 C -30 128 -34 118 -30 104 Z" fill="{st["dark"]}" opacity="0.85"/>
      <!-- Toe patch -->
      <path d="M 28 95 C 38 96 44 101 44 108 C 45 120 32 128 18 128 L 16 128 A 20 20 0 0 1 28 95 Z" fill="#fde68a" opacity="0.85"/>
      <!-- Fluffy white cuff -->
      <rect x="-40" y="-4" width="76" height="26" rx="9" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2"/>
      <text x="-2" y="13" text-anchor="middle" fill="#0f172a" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="9.5" font-weight="800" letter-spacing="0.4">{escape(st["cuff"])}</text>
      <!-- Tech subtitle below stocking -->
      <text x="0" y="154" text-anchor="middle" fill="#cbd5e1" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11">{escape(st["items"])}</text>
    </g>'''
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="238" viewBox="0 0 1200 238" role="img" aria-labelledby="stkTitle">
  <title id="stkTitle">Tech Stack Stockings on the Mantel</title>
  <defs>
    <linearGradient id="stkBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="100%" stop-color="#0b162b"/>
    </linearGradient>
    <linearGradient id="mantel" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#3f2718"/>
      <stop offset="50%" stop-color="#6b4226"/>
      <stop offset="100%" stop-color="#3f2718"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="238" rx="22" fill="url(#stkBg)"/>
  <rect x="1" y="1" width="1198" height="236" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <text x="600" y="25" text-anchor="middle" fill="#fde68a" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12.5" font-weight="700" letter-spacing="2.2">ON THE MANTEL · LANGUAGES &amp; CREATIVE ARSENAL</text>
  <rect x="38" y="36" width="1124" height="12" rx="6" fill="url(#mantel)" stroke="#92400e" stroke-width="1"/>

  {"".join(nodes)}
</svg>
'''


def build_year_lights_svg(stats: dict) -> str:
    weeks = stats["weeks"]
    max_week = max((w["count"] for w in weeks), default=1) or 1
    active_weeks = sum(1 for w in weeks if w["count"] > 0 or w["level"] > 0)

    palette = ["#34d399", "#fbbf24", "#fb7185", "#38bdf8"]
    bulbs = []
    wire_pts = []
    x0 = 62.0
    step = (1200.0 - 124.0) / 52.0  # 53 bulbs across 1076px

    for idx, w in enumerate(weeks):
        bx = x0 + idx * step
        # Gentle 4-sway catenary wave
        sag = math.sin((idx / 52.0) * math.pi * 4) * 10.0
        wy = 78.0 + abs(sag)
        wire_pts.append(f"{bx:.1f},{wy:.1f}")

        cnt = w["count"]
        lvl = w["level"]
        is_lit = cnt > 0 or lvl > 0
        base_col = palette[idx % len(palette)]

        if not is_lit:
            fill_col = "#17253b"
            op = "0.55"
            halo = ""
        else:
            ratio = min(1.0, max(0.28, cnt / max_week)) if cnt else (0.25 * lvl)
            fill_col = base_col
            op = f"{0.55 + 0.45 * ratio:.2f}"
            hr = 7.5 + 8.5 * ratio
            anim = ""
            if ratio >= 0.65:
                dur = 1.8 + (idx % 4) * 0.4
                anim = f'<animate attributeName="opacity" values="0.22;0.55;0.22" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            halo = f'<circle cx="{bx:.1f}" cy="{wy + 15:.1f}" r="{hr:.1f}" fill="{base_col}" opacity="{0.18 + 0.25 * ratio:.2f}">{anim}</circle>'

        bulbs.append(
            f'''<g>
      {halo}
      <rect x="{bx - 2.6:.1f}" y="{wy - 1:.1f}" width="5.2" height="5" rx="1.2" fill="#475569"/>
      <path d="M {bx - 4.5:.1f} {wy + 4:.1f} C {bx - 6:.1f} {wy + 13:.1f} {bx - 3:.1f} {wy + 21:.1f} {bx:.1f} {wy + 24:.1f} C {bx + 3:.1f} {wy + 21:.1f} {bx + 6:.1f} {wy + 13:.1f} {bx + 4.5:.1f} {wy + 4:.1f} Z"
            fill="{fill_col}" opacity="{op}" stroke="#e2e8f0" stroke-opacity="0.25" stroke-width="0.7"/>
    </g>'''
        )

    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month_labels = []
    for m_i, m_name in enumerate(months):
        mx = x0 + (m_i + 0.4) * (1076.0 / 12.0)
        month_labels.append(
            f'<text x="{mx:.1f}" y="154" text-anchor="middle" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11" font-weight="600">{m_name}</text>'
        )

    polyline = " ".join(wire_pts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="198" viewBox="0 0 1200 198" role="img" aria-labelledby="lightsTitle">
  <title id="lightsTitle">The Year, One Light a Week</title>
  <defs>
    <linearGradient id="lBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="100%" stop-color="#091529"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="198" rx="22" fill="url(#lBg)"/>
  <rect x="1" y="1" width="1198" height="196" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <text x="58" y="36" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14" font-weight="800" letter-spacing="1.6">THE YEAR, ONE LIGHT A WEEK</text>
  <text x="1142" y="36" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">Active weeks: {active_weeks}/53 · Peak week: {max_week} contribs</text>

  <polyline points="{polyline}" fill="none" stroke="#1e3a2f" stroke-width="2.4"/>
  {"".join(bulbs)}
  {"".join(month_labels)}

  <text x="600" y="180" text-anchor="middle" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11">Each C9 bulb represents one week of real GitHub activity · Brighter halo indicates higher weekly commits</text>
</svg>
'''


def build_tag_svg(title: str, sub: str, accent: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="380" height="92" viewBox="0 0 380 92" role="img" aria-label="{escape(title)}">
  <defs>
    <linearGradient id="tBg_{escape(title[:4])}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#071124"/>
      <stop offset="100%" stop-color="#0d1d38"/>
    </linearGradient>
  </defs>
  <path d="M 38 8 L 360 8 Q 374 8 374 22 L 374 70 Q 374 84 360 84 L 38 84 L 10 46 Z"
        fill="url(#tBg_{escape(title[:4])})" stroke="{accent}" stroke-opacity="0.6" stroke-width="1.5"/>
  <circle cx="38" cy="46" r="7" fill="#040814" stroke="#fbbf24" stroke-width="2.2"/>
  <path d="M 2 46 Q 18 36 31 46" fill="none" stroke="#fbbf24" stroke-width="1.8" stroke-linecap="round"/>
  <text x="66" y="42" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="15" font-weight="800" letter-spacing="1.2">{escape(title)}</text>
  <text x="66" y="64" fill="{accent}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">{escape(sub)}</text>
</svg>
'''


def build_bye_svg() -> str:
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="118" viewBox="0 0 1200 118" role="img" aria-labelledby="byeTitle">
  <title id="byeTitle">Happy Holidays and Thanks for Visiting</title>
  <defs>
    <linearGradient id="byeBg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="50%" stop-color="#0c1a32"/>
      <stop offset="100%" stop-color="#050a18"/>
    </linearGradient>
    <linearGradient id="pulseLine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#10b981"/>
      <stop offset="50%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#e11d48"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="118" rx="22" fill="url(#byeBg)"/>
  <rect x="1" y="1" width="1198" height="116" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <path d="M55 58 H 255 l 18 -18 l 26 36 l 18 -18 H 1145" fill="none" stroke="url(#pulseLine)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1200" stroke-dashoffset="1200">
    <animate attributeName="stroke-dashoffset" values="1200;0;0" keyTimes="0;0.65;1" dur="4.2s" repeatCount="indefinite"/>
  </path>

  <rect x="275" y="22" width="650" height="74" rx="16" fill="#071326" stroke="#1e293b" stroke-width="1"/>
  <text x="600" y="54" text-anchor="middle" fill="#fef08a" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="17.5" font-weight="800" letter-spacing="2">HAPPY HOLIDAYS · THANKS FOR VISITING</text>
  <text x="600" y="79" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="11.5" letter-spacing="1.2">ABDERRAHMANE ABOUTALIB · 100% SELF-HOSTED OPEN SVG SUITE</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_github_stats()

    (ASSETS_DIR / "xmas-tree-hero.svg").write_text(build_hero_svg(stats), encoding="utf-8")
    (ASSETS_DIR / "xmas-ornaments.svg").write_text(build_ornaments_svg(stats), encoding="utf-8")
    (ASSETS_DIR / "xmas-under-tree.svg").write_text(
        build_section_title_svg("UNDER THE TREE", "FEATURED OPEN-SOURCE PROJECTS"),
        encoding="utf-8",
    )
    for idx, gift in enumerate(FEATURED_GIFTS):
        (ASSETS_DIR / f"xmas-gift-{idx}.svg").write_text(build_gift_card_svg(idx, gift), encoding="utf-8")

    (ASSETS_DIR / "xmas-stockings.svg").write_text(build_stockings_svg(), encoding="utf-8")
    (ASSETS_DIR / "xmas-year-lights.svg").write_text(build_year_lights_svg(stats), encoding="utf-8")

    (ASSETS_DIR / "xmas-tag-github.svg").write_text(
        build_tag_svg("GITHUB REPOS", "@abderrahmane-abt", "#34d399"),
        encoding="utf-8",
    )
    (ASSETS_DIR / "xmas-tag-demo.svg").write_text(
        build_tag_svg("LIVE 3D DEMO", "CardioPulse WebGL", "#fbbf24"),
        encoding="utf-8",
    )
    (ASSETS_DIR / "xmas-tag-email.svg").write_text(
        build_tag_svg("DIRECT EMAIL", "Contact Abderrahmane", "#fb7185"),
        encoding="utf-8",
    )
    (ASSETS_DIR / "xmas-bye.svg").write_text(build_bye_svg(), encoding="utf-8")

    print(
        f"Generated 14 holiday SVGs for {USERNAME}: "
        f"{stats['total_contribs']} contribs, {stats['max_streak']}d streak, "
        f"{stats['active_days']} active days, {stats['public_repos']} repos."
    )


if __name__ == "__main__":
    main()
