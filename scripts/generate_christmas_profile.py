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

PORTRAIT_28X28 = [
    "0000000000000000000000000000",
    "0000006000006430500007070000",
    "0000670000004431000004570000",
    "0000000000065445411000070000",
    "0050000000620000000000040000",
    "0500000064201000000000010000",
    "0000066433342100000000007000",
    "0000640467645775210000000300",
    "0000420753510034410000000400",
    "0006442644636743200000000300",
    "0064765056637767631333000300",
    "0644437337747766433444200400",
    "0434434735577766434444000600",
    "0344444745777774444452001600",
    "4444454447777764434540001500",
    "3444455677777764433440004000",
    "4444455677777764434440016000",
    "4444445477777744334443450000",
    "4444445567777642344433000000",
    "4443213237776334444443360000",
    "4211100017743344446443310600",
    "0011100000036446446444330113",
    "0000000000036644446343410110",
    "0000000000017574446343501111",
    "0000000000014767665434101121",
    "0000000000010675564341002331",
    "0000000000010157776410113331",
    "0000000000010113553001113321",
]

NAME_57X7 = [
    "001000100000000000000000000010000000000010000111000010000",
    "001101100000000000000000000000000000000110001000100110000",
    "001010100111000111001011000110001000100010001001100010000",
    "001010101000101000101100100010000101000010001010100010000",
    "001000101000101000101000000010000010000010001100100010000",
    "001000101000101000101000000010000101000010001000100010000",
    "001000100111000111001000000111001000100111000111000111000",
]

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
        "records": records,
        "avatar_b64": avatar_b64,
        "updated_date": dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y"),
    }


def build_whoami_matrix_svg(stats: dict) -> str:
    # Holiday 8-shade portrait palette (midnight -> mulled crimson -> warm amber -> starlight gold)
    portrait_shades = [
        "#0b1629",  # 0: unlit midnight tile
        "#1d1526",  # 1: deep winter shadow
        "#4c1d28",  # 2: dark mulled ruby
        "#881337",  # 3: holiday crimson
        "#b45309",  # 4: spiced amber
        "#d97706",  # 5: ornament gold
        "#fbbf24",  # 6: bright holiday gold
        "#fef08a",  # 7: starlight cream-gold
    ]

    # Holiday 5-level contribution palette (midnight -> pine -> emerald -> ruby -> gold)
    contrib_levels = [
        "#0b1629",  # 0: empty
        "#064e3b",  # 1: pine green
        "#10b981",  # 2: festive emerald
        "#e11d48",  # 3: ornament ruby
        "#fbbf24",  # 4: starlight gold
    ]
    lit_letter = "#fde047"  # Moorix101 morph target color

    # Build CSS keyframes for each (initial_level 0..4, target 0 or 4)
    kf_rules = [
        "text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace}",
        "@keyframes xmpop{0%{opacity:0;transform:scale(.2)}1.93%{opacity:1;transform:scale(1.16)}3.21%{opacity:1;transform:scale(1)}88%{opacity:1;transform:scale(1)}91%{opacity:0;transform:scale(.2)}100%{opacity:0;transform:scale(.2)}}",
        "@keyframes xmsweep{0%{transform:translateX(0)}32%{transform:translateX(0)}43%{transform:translateX(920px)}100%{transform:translateX(920px)}}",
        "@keyframes xmfade{0%{opacity:0;transform:translateY(6px)}3.21%{opacity:1;transform:translateY(0)}88%{opacity:1;transform:translateY(0)}91%{opacity:0;transform:translateY(6px)}100%{opacity:0;transform:translateY(6px)}}",
        ".xmpop{animation:xmpop 14s ease-out infinite backwards;transform-box:fill-box;transform-origin:center}",
        ".xmsweep{animation:xmsweep 14s ease-in-out infinite backwards}",
        ".xmfade{animation:xmfade 14s ease-out infinite backwards}",
    ]
    for lv in range(5):
        c_init = contrib_levels[lv]
        for tgt, c_end in ((0, contrib_levels[0]), (4, lit_letter)):
            kf_rules.append(
                f"@keyframes xmg{lv}{tgt}{{0%{{opacity:0;transform:scale(.3);fill:{c_init}}}"
                f"1.93%{{opacity:1;transform:scale(1.14)}}3.21%{{opacity:1;transform:scale(1);fill:{c_init}}}"
                f"15%{{fill:{c_init}}}18.6%{{fill:{c_end}}}88%{{opacity:1;transform:scale(1);fill:{c_end}}}"
                f"91%{{opacity:0;transform:scale(.3);fill:{c_end}}}100%{{opacity:0;transform:scale(.3);fill:{c_init}}}}}"
            )
            kf_rules.append(
                f".xmg{lv}{tgt}{{animation:xmg{lv}{tgt} 14s ease-out infinite backwards;transform-box:fill-box;transform-origin:center}}"
            )

    delays_used: set[int] = {10, 60, 70, 73, 80, 83, 85, 86, 89, 92, 95}
    left_rects = []
    px0, py0, ptile, ppitch = 36.0, 30.0, 10.2, 12.15
    for r in range(28):
        for c in range(28):
            shade_idx = int(PORTRAIT_28X28[r][c])
            dist = math.hypot(c - 13.5, r - 13.5)
            d_step = min(90, max(3, int(3 + dist * 3.8)))
            delays_used.add(d_step)
            x = px0 + c * ppitch
            y = py0 + r * ppitch
            left_rects.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{ptile}" height="{ptile}" rx="1.8" '
                f'fill="{portrait_shades[shade_idx]}" class="xmpop xmd{d_step}"/>'
            )

    # Build 57x7 contribution level matrix from real daily records
    recs = stats.get("records") or []
    needed = 57 * 7
    lvl_stream = [lv for _, lv, _ in recs[-needed:]]
    if len(lvl_stream) < needed:
        lvl_stream = [0] * (needed - len(lvl_stream)) + lvl_stream

    right_rects = []
    clip_rects = []
    rx0, ry0, rtile, rpitch = 420.0, 96.0, 10.4, 12.95
    for col in range(57):
        for row in range(7):
            lv = lvl_stream[col * 7 + row]
            is_name = NAME_57X7[row][col] == "1"
            tgt = 4 if is_name else 0
            d_step = min(90, max(4, int(6 + col * 1.4 + row * 0.6)))
            delays_used.add(d_step)
            x = rx0 + col * rpitch
            y = ry0 + row * rpitch
            base_fill = lit_letter if is_name else contrib_levels[0]
            right_rects.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{rtile}" height="{rtile}" rx="2.3" '
                f'fill="{base_fill}" class="xmg{lv}{tgt} xmd{d_step}"/>'
            )
            if is_name:
                clip_rects.append(
                    f'<rect x="{x:.2f}" y="{y:.2f}" width="{rtile}" height="{rtile}" rx="2.3"/>'
                )

    for d in sorted(delays_used):
        kf_rules.append(f".xmd{d}{{animation-delay:{d * 0.02:.2f}s}}")
    kf_rules.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")

    # Legend squares aligned to right edge of 57x7 grid (right edge ~ 1155.5)
    leg_boxes = []
    lx_start = 1044.0
    for i, lcol in enumerate(contrib_levels):
        d_step = 80 + i * 3
        leg_boxes.append(
            f'<rect x="{lx_start + i * 15:.1f}" y="201" width="11.5" height="11.5" rx="2.2" fill="{lcol}" class="xmpop xmd{d_step}"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="398" viewBox="0 0 1200 398" role="img" aria-label="Moorix101 - Abderrahmane Aboutalib">
<style>
{chr(10).join(kf_rules)}
</style>
<defs>
  <linearGradient id="xmBg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#040814"/>
    <stop offset="55%" stop-color="#081226"/>
    <stop offset="100%" stop-color="#0d1d35"/>
  </linearGradient>
  <linearGradient id="xmTrim" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#050a18"/>
    <stop offset="20%" stop-color="#10b981"/>
    <stop offset="50%" stop-color="#fbbf24"/>
    <stop offset="80%" stop-color="#e11d48"/>
    <stop offset="100%" stop-color="#050a18"/>
  </linearGradient>
  <linearGradient id="xmsw" x1="0" x2="1" y1="0" y2="0">
    <stop offset="0" stop-color="#fef08a" stop-opacity="0"/>
    <stop offset="0.5" stop-color="#ffffff" stop-opacity="0.78"/>
    <stop offset="1" stop-color="#fef08a" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="xmGlowGold" cx="18%" cy="48%" r="36%">
    <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.14"/>
    <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="xmGlowRed" cx="76%" cy="35%" r="40%">
    <stop offset="0%" stop-color="#e11d48" stop-opacity="0.11"/>
    <stop offset="100%" stop-color="#e11d48" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="xmnm">{"".join(clip_rects)}</clipPath>
</defs>

<rect width="1200" height="398" rx="22" fill="url(#xmBg)"/>
<rect width="1200" height="398" rx="22" fill="url(#xmGlowGold)"/>
<rect width="1200" height="398" rx="22" fill="url(#xmGlowRed)"/>
<rect x="1" y="1" width="1198" height="396" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>
<rect x="60" y="1" width="1080" height="2.5" rx="1.2" fill="url(#xmTrim)" opacity="0.85"/>

<g>{"".join(left_rects)}{"".join(right_rects)}</g>
<g clip-path="url(#xmnm)"><rect x="240" y="92" width="180" height="98" fill="url(#xmsw)" class="xmsweep"/></g>

<text x="420" y="72" font-size="17.5" fill="#94a3b8" class="xmfade xmd10">~/abderrahmane-abt <tspan fill="#fbbf24" font-weight="700">$</tspan> <tspan fill="#f8fafc">whoami</tspan></text>

<text x="1036" y="211" font-size="13" fill="#94a3b8" text-anchor="end" class="xmfade xmd80">Less</text>
{"".join(leg_boxes)}
<text x="1125" y="211" font-size="13" fill="#94a3b8" class="xmfade xmd95">More</text>

<text x="420" y="266" font-size="33" font-weight="800" fill="#f8fafc" style="font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif" class="xmfade xmd60">Abderrahmane Aboutalib</text>
<text x="420" y="298" font-size="15" font-weight="700" fill="#6ee7b7" letter-spacing="0.8" class="xmfade xmd70">FULL-STACK · 3D WEB · AI / ML · MOBILE</text>

<path class="xmpop xmd70" d="M429 346c-4.5-5.5-7.2-9-7.2-12.6a7.2 7.2 0 0 1 14.4 0c0 3.6-2.7 7.1-7.2 12.6z" fill="none" stroke="#fb7185" stroke-width="2"/>
<circle class="xmpop xmd70" cx="429" cy="333.4" r="2.4" fill="#fb7185"/>
<text x="447" y="342" font-size="18" class="xmfade xmd73"><tspan fill="#cbd5e1">Morocco</tspan><tspan fill="#475569">  ·  </tspan><tspan fill="#fde047">@abderrahmane-abt</tspan></text>
</svg>
'''


def build_hero_svg(stats: dict) -> str:
    # Deterministic gentle snow particles
    snow_items = []
    for idx in range(30):
        sx = 40 + (idx * 41) % 1120
        r = 1.3 + (idx % 4) * 0.65
        dur = 6.8 + (idx % 6) * 1.3
        begin = -(idx * 0.85)
        op = 0.22 + (idx % 4) * 0.12
        snow_items.append(
            f'<circle cx="{sx}" cy="-10" r="{r:.1f}" fill="#e2e8f0" opacity="{op:.2f}">'
            f'<animate attributeName="cy" from="-12" to="455" dur="{dur:.1f}s" begin="{begin:.2f}s" repeatCount="indefinite"/>'
            f"</circle>"
        )

    # Centered full-width Lit Repository Commit Tree (cx = 600)
    tree_tiers = [
        (118, "LuxTorch", "#fde047", 150),
        (160, "Quizzy  ·  LetsPark", "#7dd3fc", 240),
        (202, "ForjaVIP  ·  TeleVault", "#6ee7b7", 320),
        (244, "CardioGuard  ·  ESTSBConnect", "#fda4af", 405),
        (286, "BlenderxAntigravity  ·  Lost-Found", "#fde047", 485),
        (328, "3D_Shirt_Configurator  ·  LostFound", "#7dd3fc", 560),
        (370, "PlantDiseaseDetectionAi  ·  CardioPulse-ESP32", "#6ee7b7", 650),
    ]

    pine_polys = []
    tier_texts = []
    fairy_bulbs = []
    bulb_palette = ["#fde047", "#fb7185", "#34d399", "#38bdf8", "#f472b6"]

    cx = 600
    for idx, (ty, label, tcolor, half_span) in enumerate(tree_tiers):
        top_y = ty - 40
        bot_y = ty + 16
        hw = half_span * 0.56
        top_hw = max(24, hw * 0.40)
        pine_polys.append(
            f'<polygon points="{cx - top_hw:.1f},{top_y} {cx + top_hw:.1f},{top_y} '
            f'{cx + hw:.1f},{bot_y} {cx - hw:.1f},{bot_y}" '
            f'fill="url(#pineGrad)" stroke="#10b981" stroke-opacity="0.30" stroke-width="1.3"/>'
        )
        gx1, gx2 = cx - hw + 12, cx + hw - 12
        gy = ty + 8
        pine_polys.append(
            f'<path d="M{gx1:.1f} {gy - 4:.1f} Q {cx} {gy + 12:.1f} {gx2:.1f} {gy - 4:.1f}" '
            f'fill="none" stroke="#fbbf24" stroke-opacity="0.30" stroke-width="1.5" stroke-dasharray="5 5"/>'
        )
        tier_texts.append(
            f'<text x="{cx}" y="{ty}" fill="{tcolor}" font-size="14.5" font-weight="700" '
            f'letter-spacing="0.8" filter="url(#softGlow)">{escape(label)}</text>'
        )
        for b_i, bx in enumerate([gx1 + 4, gx2 - 4, cx + ((-1) ** idx) * (hw * 0.45)]):
            by = gy - 2 if b_i < 2 else gy + 4
            bc = bulb_palette[(idx * 3 + b_i) % len(bulb_palette)]
            dur = 1.8 + ((idx + b_i) % 5) * 0.45
            fairy_bulbs.append(
                f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.5" fill="{bc}" filter="url(#softGlow)">'
                f'<animate attributeName="opacity" values="0.42;1;0.42" dur="{dur:.2f}s" repeatCount="indefinite"/>'
                f"</circle>"
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="456" viewBox="0 0 1200 456" role="img" aria-labelledby="heroTitle">
  <title id="heroTitle">Abderrahmane Aboutalib Commit Tree</title>
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#040814"/>
      <stop offset="52%" stop-color="#081226"/>
      <stop offset="100%" stop-color="#0d1d35"/>
    </linearGradient>
    <linearGradient id="pineGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b3b2e" stop-opacity="0.93"/>
      <stop offset="100%" stop-color="#052019" stop-opacity="0.97"/>
    </linearGradient>
    <radialGradient id="auroraGreen" cx="50%" cy="28%" r="45%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auroraRed" cx="22%" cy="22%" r="34%">
      <stop offset="0%" stop-color="#e11d48" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#e11d48" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auroraGold" cx="78%" cy="24%" r="34%">
      <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="starHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fef08a" stop-opacity="0.88"/>
      <stop offset="45%" stop-color="#f59e0b" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <filter id="softGlow" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="3.2" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="456" rx="22" fill="url(#skyGrad)"/>
  <rect width="1200" height="456" rx="22" fill="url(#auroraGreen)"/>
  <rect width="1200" height="456" rx="22" fill="url(#auroraRed)"/>
  <rect width="1200" height="456" rx="22" fill="url(#auroraGold)"/>
  <rect x="1" y="1" width="1198" height="454" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <g>{"".join(snow_items)}</g>

  <path d="M0 420 Q 320 396 600 416 T 1200 412 L 1200 456 L 0 456 Z" fill="#0b192f" opacity="0.92"/>
  <path d="M210 424 Q 600 394 990 424" fill="none" stroke="#38bdf8" stroke-opacity="0.22" stroke-width="2"/>

  <rect x="576" y="388" width="48" height="46" rx="6" fill="#5c3a21" stroke="#78350f" stroke-width="1.5"/>
  <ellipse cx="600" cy="436" rx="120" ry="11" fill="#e2e8f0" opacity="0.16"/>

  <g>{"".join(pine_polys)}</g>
  <g>{"".join(fairy_bulbs)}</g>

  <g font-family="ui-monospace, SFMono-Regular, Menlo, monospace" text-anchor="middle">
    {"".join(tier_texts)}
  </g>

  <g transform="translate(600 54)">
    <circle r="34" fill="url(#starHalo)">
      <animate attributeName="r" values="28;39;28" dur="2.6s" repeatCount="indefinite"/>
    </circle>
    <polygon points="0,-24 5.5,-6.5 24,0 5.5,6.5 0,24 -5.5,6.5 -24,0 -5.5,-6.5" fill="#fef08a" stroke="#f59e0b" stroke-width="1.2"/>
    <polygon points="0,-13 3.5,-3.5 13,0 3.5,3.5 0,13 -3.5,3.5 -13,0 -3.5,-3.5" fill="#ffffff" opacity="0.88"/>
  </g>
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
      <text x="{cx}" y="{cy + 8}" text-anchor="middle" fill="#ffffff" font-family="system-ui, -apple-system, 'Segoe UI', sans-serif" font-size="22" font-weight="800">{escape(b["val"])}</text>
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


def build_section_title_svg(title: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="68" viewBox="0 0 1200 68" role="img" aria-label="{escape(title)}">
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
  <rect width="1200" height="68" rx="18" fill="url(#secBg)"/>
  <rect x="1" y="1" width="1198" height="66" rx="17" fill="none" stroke="#1e293b" stroke-width="1.4"/>
  <line x1="90" y1="34" x2="390" y2="34" stroke="url(#secLine)" stroke-width="2" opacity="0.75"/>
  <line x1="810" y1="34" x2="1110" y2="34" stroke="url(#secLine)" stroke-width="2" opacity="0.75"/>
  <circle cx="408" cy="34" r="4" fill="#e11d48"/>
  <circle cx="422" cy="34" r="3" fill="#fbbf24"/>
  <circle cx="792" cy="34" r="4" fill="#10b981"/>
  <circle cx="778" cy="34" r="3" fill="#fbbf24"/>
  <text x="600" y="40" text-anchor="middle" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="17" font-weight="800" letter-spacing="3">{escape(title)}</text>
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

  <text x="104" y="65" fill="#f8fafc" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="23" font-weight="800">{escape(gift["title"])}</text>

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

  <text x="600" y="25" text-anchor="middle" fill="#fde68a" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13" font-weight="700" letter-spacing="2.5">TECH STACK</text>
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
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="174" viewBox="0 0 1200 174" role="img" aria-labelledby="lightsTitle">
  <title id="lightsTitle">Weekly Activity</title>
  <defs>
    <linearGradient id="lBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#050a18"/>
      <stop offset="100%" stop-color="#091529"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="174" rx="22" fill="url(#lBg)"/>
  <rect x="1" y="1" width="1198" height="172" rx="21" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <text x="58" y="36" fill="#f8fafc" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="14" font-weight="800" letter-spacing="1.6">WEEKLY ACTIVITY</text>
  <text x="1142" y="36" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="12">{active_weeks}/53 active weeks · {max_week} peak</text>

  <polyline points="{polyline}" fill="none" stroke="#1e3a2f" stroke-width="2.4"/>
  {"".join(bulbs)}
  {"".join(month_labels)}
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
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="96" viewBox="0 0 1200 96" role="img" aria-labelledby="byeTitle">
  <title id="byeTitle">Abderrahmane Aboutalib</title>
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
  <rect width="1200" height="96" rx="20" fill="url(#byeBg)"/>
  <rect x="1" y="1" width="1198" height="94" rx="19" fill="none" stroke="#1e293b" stroke-width="1.5"/>

  <path d="M55 48 H 305 l 16 -16 l 22 32 l 16 -16 H 1145" fill="none" stroke="url(#pulseLine)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="1200" stroke-dashoffset="1200">
    <animate attributeName="stroke-dashoffset" values="1200;0;0" keyTimes="0;0.65;1" dur="4.2s" repeatCount="indefinite"/>
  </path>

  <rect x="330" y="22" width="540" height="52" rx="14" fill="#071326" stroke="#1e293b" stroke-width="1"/>
  <text x="600" y="53" text-anchor="middle" fill="#fef08a" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="15.5" font-weight="800" letter-spacing="2">HAPPY HOLIDAYS · ABDERRAHMANE ABOUTALIB</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    stats = fetch_github_stats()

    (ASSETS_DIR / "xmas-whoami.svg").write_text(build_whoami_matrix_svg(stats), encoding="utf-8")
    (ASSETS_DIR / "xmas-tree-hero.svg").write_text(build_hero_svg(stats), encoding="utf-8")
    (ASSETS_DIR / "xmas-ornaments.svg").write_text(build_ornaments_svg(stats), encoding="utf-8")
    (ASSETS_DIR / "xmas-under-tree.svg").write_text(
        build_section_title_svg("FEATURED PROJECTS"),
        encoding="utf-8",
    )
    for idx, gift in enumerate(FEATURED_GIFTS):
        (ASSETS_DIR / f"xmas-gift-{idx}.svg").write_text(build_gift_card_svg(idx, gift), encoding="utf-8")

    (ASSETS_DIR / "xmas-stockings.svg").write_text(build_stockings_svg(), encoding="utf-8")
    (ASSETS_DIR / "xmas-year-lights.svg").write_text(build_year_lights_svg(stats), encoding="utf-8")

    (ASSETS_DIR / "xmas-tag-github.svg").write_text(
        build_tag_svg("GITHUB", "@abderrahmane-abt", "#34d399"),
        encoding="utf-8",
    )
    (ASSETS_DIR / "xmas-tag-demo.svg").write_text(
        build_tag_svg("CARDIOPULSE 3D", "Live WebGL Demo", "#fbbf24"),
        encoding="utf-8",
    )
    (ASSETS_DIR / "xmas-tag-email.svg").write_text(
        build_tag_svg("EMAIL", "Get in touch", "#fb7185"),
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
