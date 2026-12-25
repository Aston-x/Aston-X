#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""根据 GitHub API 自动生成主页 README 所需的深浅主题 SVG 资源（零第三方依赖）。

生成文件：
  - assets/hero-dark.svg / assets/hero-light.svg
  - assets/receipt-dark.svg / assets/receipt-light.svg
  - assets/cat__dark.svg（仅原地更新底栏状态点、状态文案与更新日期，保留原画面与动画）
  - assets/stats.json（最近一次抓取摘要，供审计或状态联动使用）
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "Aston-x")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT / "assets"
TZ_CN = dt.timezone(dt.timedelta(hours=8))


def gh_request(url: str, method: str = "GET", payload: dict | None = None) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics() -> dict:
    user = gh_request(f"https://api.github.com/users/{USERNAME}")
    repos = gh_request(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    public_repos = [r for r in repos if not r.get("private")]

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in public_repos)
    lang_count: dict[str, int] = {}
    latest_push = ""
    latest_repo = ""
    for r in public_repos:
        lang = r.get("language")
        if lang:
            lang_count[lang] = lang_count.get(lang, 0) + 1
        pushed = r.get("pushed_at") or ""
        if pushed > latest_push:
            latest_push = pushed
            latest_repo = r.get("name") or ""

    top_lang = max(lang_count, key=lang_count.get) if lang_count else "Python"
    recent_commits = None
    if TOKEN:
        query = {
            "query": (
                "query($login:String!){ user(login:$login){ "
                "contributionsCollection{ totalCommitContributions totalPullRequestContributions } } }"
            ),
            "variables": {"login": USERNAME},
        }
        try:
            gql = gh_request("https://api.github.com/graphql", method="POST", payload=query)
            cc = gql["data"]["user"]["contributionsCollection"]
            recent_commits = int(cc["totalCommitContributions"])
        except (urllib.error.URLError, KeyError, TypeError, ValueError):
            recent_commits = None

    now_cn = dt.datetime.now(TZ_CN)
    created_date = (user.get("created_at") or "")[:10]
    days_since_push = 999
    if latest_push:
        try:
            pushed_dt = dt.datetime.fromisoformat(latest_push.replace("Z", "+00:00"))
            days_since_push = max(0, (now_cn - pushed_dt.astimezone(TZ_CN)).days)
        except ValueError:
            days_since_push = 0

    if days_since_push <= 1:
        mood_code = "active"
        mood = "精力满满 · 刚理完书架"
    elif days_since_push <= 3:
        mood_code = "tea"
        mood = "营业中 · 边喝茶边看书"
    else:
        mood_code = "sleep"
        mood = "柜台打盹中 · 欢迎叫醒"

    return {
        "username": USERNAME,
        "public_repos": int(user.get("public_repos", len(public_repos))),
        "followers": int(user.get("followers", 0)),
        "total_stars": total_stars,
        "top_lang": top_lang,
        "recent_commits": recent_commits,
        "latest_repo": latest_repo,
        "days_since_push": days_since_push,
        "mood_code": mood_code,
        "mood": mood,
        "created_date": created_date,
        "updated_date": now_cn.strftime("%Y-%m-%d"),
        "updated_time": now_cn.strftime("%Y-%m-%d %H:%M CST"),
        "is_night": now_cn.hour >= 20 or now_cn.hour < 6,
    }


def _bookshelf_books(x0: int, y_bottom: int, total_w: int, seed: int) -> str:
    """绘制一排高低/颜色/斜度各异的旧书脊（纯矢量装饰）。"""
    palette = ["#6b3326", "#2c4a3e", "#2b3a55", "#7f4f24", "#5c2c3f", "#4a4e69", "#8c5a3c", "#3a4f41", "#6c3f31"]
    parts = []
    x = x0
    idx = 0
    while x < x0 + total_w - 10:
        w = 8 + ((idx * 7 + seed * 3) % 8)
        if x + w > x0 + total_w:
            break
        h = 34 + ((idx * 11 + seed * 5) % 20)
        y = y_bottom - h
        color = palette[(idx * 3 + seed) % len(palette)]
        tilt = 0
        if idx % 9 == 4 and x + w + 8 < x0 + total_w:
            tilt = -7
        tx = f' transform="rotate({tilt} {x + w/2:.1f} {y_bottom})"' if tilt else ""
        parts.append(f'<g{tx}>')
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="1.2" fill="{color}" stroke="#140f0c" stroke-width="0.6"/>')
        parts.append(f'<rect x="{x + 1}" y="{y + 1}" width="1.8" height="{h - 2}" fill="#ffffff" opacity="0.08"/>')
        if h >= 42:
            parts.append(f'<line x1="{x + 1.5}" y1="{y + 8}" x2="{x + w - 1.5}" y2="{y + 8}" stroke="#e9c46a" stroke-width="0.8" opacity="0.55"/>')
            parts.append(f'<line x1="{x + 1.5}" y1="{y + h - 9}" x2="{x + w - 1.5}" y2="{y + h - 9}" stroke="#e9c46a" stroke-width="0.8" opacity="0.45"/>')
        parts.append('</g>')
        x += w + (2 if tilt else 1)
        idx += 1
    return "".join(parts)


def render_cat_scene(m: dict, dark: bool) -> str:
    """绘制精细的深夜旧书店黑猫店长矢量 SVG（含夜窗、书架、绿罩台灯、翻开旧书与动画）。"""
    frame_stroke = "#30363d" if dark else "#d0d7de"
    mood_code = m.get("mood_code", "active")
    is_sleep = mood_code == "sleep"
    mood_label = html.escape(m.get("mood", "深夜营业中"))
    updated = html.escape(m.get("updated_date", ""))

    # 书架书脊
    shelf_mid_top = _bookshelf_books(134, 92, 198, 1)
    shelf_mid_bot = _bookshelf_books(134, 174, 198, 4)
    shelf_r_top = _bookshelf_books(364, 92, 126, 7)
    shelf_r_bot = _bookshelf_books(364, 174, 126, 9)

    eyes_open = '''
      <g class="cat-blink">
        <!-- 左眼 -->
        <ellipse cx="211" cy="147" rx="13.5" ry="12.8" fill="url(#irisGrad)" stroke="#0e0c12" stroke-width="1.8"/>
        <ellipse cx="212" cy="147" rx="6.6" ry="8.4" fill="#120d16"/>
        <ellipse cx="207.5" cy="141.5" rx="3.8" ry="3.2" fill="#ffffff" transform="rotate(-18 207.5 141.5)"/>
        <circle cx="216.5" cy="152.5" r="1.7" fill="#fef3c7" opacity="0.92"/>
        <path d="M 202 155.5 Q 211 160.5 220 155.5" fill="none" stroke="#fde68a" stroke-width="1.5" opacity="0.55" stroke-linecap="round"/>
        <!-- 右眼 -->
        <ellipse cx="261" cy="147" rx="13.5" ry="12.8" fill="url(#irisGrad)" stroke="#0e0c12" stroke-width="1.8"/>
        <ellipse cx="260" cy="147" rx="6.6" ry="8.4" fill="#120d16"/>
        <ellipse cx="256.5" cy="141.5" rx="3.8" ry="3.2" fill="#ffffff" transform="rotate(-18 256.5 141.5)"/>
        <circle cx="265.5" cy="152.5" r="1.7" fill="#fef3c7" opacity="0.92"/>
        <path d="M 252 155.5 Q 261 160.5 270 155.5" fill="none" stroke="#fde68a" stroke-width="1.5" opacity="0.55" stroke-linecap="round"/>
        <!-- 上眼线与温柔眼尾 -->
        <path d="M 195 142 Q 211 129 225 141" fill="none" stroke="#09070b" stroke-width="3" stroke-linecap="round"/>
        <path d="M 247 141 Q 261 129 277 142" fill="none" stroke="#09070b" stroke-width="3" stroke-linecap="round"/>
      </g>'''

    eyes_sleep = '''
      <g>
        <path d="M 198 148 Q 211 157 224 148" fill="none" stroke="#f6c177" stroke-width="3" stroke-linecap="round"/>
        <path d="M 248 148 Q 261 157 274 148" fill="none" stroke="#f6c177" stroke-width="3" stroke-linecap="round"/>
        <path d="M 198 148 L 194 152 M 274 148 L 278 152" stroke="#f6c177" stroke-width="1.8" stroke-linecap="round" opacity="0.75"/>
        <text class="zzz1 mono" x="288" y="112" font-size="14" font-weight="700" fill="#fde68a">z</text>
        <text class="zzz2 mono" x="303" y="96" font-size="18" font-weight="700" fill="#f9a8d4">Z</text>
      </g>'''

    eyes_block = eyes_sleep if is_sleep else eyes_open

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 344" width="520" height="344" role="img" aria-label="旧书店黑猫店长">
  <defs>
    <style>
      .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Courier New", monospace; }}
      @keyframes blink {{ 0%, 45%, 49%, 94%, 100% {{ transform: scaleY(1); }} 47%, 96% {{ transform: scaleY(0.08); }} }}
      @keyframes tailSway {{ 0%, 100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(8deg); }} }}
      @keyframes steamRise {{ 0% {{ opacity: 0; transform: translateY(4px); }} 40% {{ opacity: 0.55; }} 100% {{ opacity: 0; transform: translateY(-14px); }} }}
      @keyframes moteFloat {{ 0%, 100% {{ opacity: 0.15; transform: translateY(0px); }} 50% {{ opacity: 0.85; transform: translateY(-7px); }} }}
      @keyframes starTwinkle {{ 0%, 100% {{ opacity: 0.35; }} 50% {{ opacity: 1; }} }}
      @keyframes zzzFloat {{ 0% {{ opacity: 0; transform: translate(0, 0); }} 35% {{ opacity: 1; }} 100% {{ opacity: 0; transform: translate(8px, -16px); }} }}
      .cat-blink {{ transform-box: fill-box; transform-origin: center; animation: blink 5s infinite; }}
      .cat-tail {{ transform-box: fill-box; transform-origin: 100% 90%; animation: tailSway 3.6s ease-in-out infinite; }}
      .steam1 {{ animation: steamRise 2.6s ease-in-out infinite; }}
      .steam2 {{ animation: steamRise 2.6s ease-in-out 1.1s infinite; }}
      .mote {{ animation: moteFloat 3.4s ease-in-out infinite; }}
      .twinkle {{ animation: starTwinkle 2.8s ease-in-out infinite; }}
      .zzz1 {{ animation: zzzFloat 2.6s ease-out infinite; }}
      .zzz2 {{ animation: zzzFloat 2.6s ease-out 0.9s infinite; }}
    </style>

    <linearGradient id="wallBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#191d2b"/>
      <stop offset="52%" stop-color="#221e28"/>
      <stop offset="100%" stop-color="#2d2420"/>
    </linearGradient>
    <linearGradient id="nightSky" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="58%" stop-color="#1e293b"/>
      <stop offset="100%" stop-color="#334155"/>
    </linearGradient>
    <linearGradient id="woodShelf" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#4a3325"/>
      <stop offset="100%" stop-color="#2c1d15"/>
    </linearGradient>
    <linearGradient id="counterWood" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#7c5434"/>
      <stop offset="28%" stop-color="#5d3d24"/>
      <stop offset="100%" stop-color="#382315"/>
    </linearGradient>
    <linearGradient id="lampShade" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4ade80"/>
      <stop offset="40%" stop-color="#15803d"/>
      <stop offset="100%" stop-color="#064e3b"/>
    </linearGradient>
    <linearGradient id="brassGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#92632b"/>
      <stop offset="45%" stop-color="#f6d27a"/>
      <stop offset="100%" stop-color="#7a4e1d"/>
    </linearGradient>
    <linearGradient id="lampCone" x1="65%" y1="0%" x2="35%" y2="100%">
      <stop offset="0%" stop-color="#fde68a" stop-opacity="0.42"/>
      <stop offset="45%" stop-color="#fbbf24" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="lampHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fef3c7" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#f59e0b" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="furBody" cx="58%" cy="28%" r="72%">
      <stop offset="0%" stop-color="#3d3646"/>
      <stop offset="42%" stop-color="#221e28"/>
      <stop offset="100%" stop-color="#110f15"/>
    </radialGradient>
    <radialGradient id="furHead" cx="62%" cy="34%" r="70%">
      <stop offset="0%" stop-color="#433a4c"/>
      <stop offset="42%" stop-color="#231f2a"/>
      <stop offset="100%" stop-color="#121016"/>
    </radialGradient>
    <linearGradient id="earInner" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#e8a5bd"/>
      <stop offset="100%" stop-color="#7a3e58"/>
    </linearGradient>
    <radialGradient id="irisGrad" cx="48%" cy="62%" r="65%">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="46%" stop-color="#f59e0b"/>
      <stop offset="100%" stop-color="#78350f"/>
    </radialGradient>
    <radialGradient id="blush" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f472b6" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#f472b6" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ribbonGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#e11d48"/>
      <stop offset="55%" stop-color="#be123c"/>
      <stop offset="100%" stop-color="#7f1d1d"/>
    </linearGradient>
    <radialGradient id="bellGrad" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#fef9c3"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#92400e"/>
    </radialGradient>
    <linearGradient id="pageL" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#e8dbc0"/>
      <stop offset="82%" stop-color="#faf3e3"/>
      <stop offset="100%" stop-color="#d2c1a0"/>
    </linearGradient>
    <linearGradient id="pageR" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#cfc0a2"/>
      <stop offset="22%" stop-color="#faf3e3"/>
      <stop offset="100%" stop-color="#e5d5b7"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="0" y="0" width="520" height="344" rx="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- 墙壁底色 -->
    <rect x="0" y="0" width="520" height="314" fill="url(#wallBg)"/>

    <!-- 左侧夜窗 -->
    <g>
      <rect x="22" y="22" width="84" height="174" rx="2" fill="url(#nightSky)" stroke="#3d2b20" stroke-width="6"/>
      <circle cx="54" cy="60" r="14" fill="#fef3c7" opacity="0.9"/>
      <circle cx="60" cy="56" r="12" fill="#172033"/>
      <circle class="twinkle" cx="84" cy="48" r="1.5" fill="#fef9c3"/>
      <circle class="twinkle" cx="42" cy="96" r="1.1" fill="#e0e7ff" style="animation-delay:0.8s;"/>
      <circle class="twinkle" cx="88" cy="128" r="1.3" fill="#fef9c3" style="animation-delay:1.5s;"/>
      <rect x="61" y="22" width="5" height="174" fill="#3d2b20"/>
      <rect x="22" y="108" width="84" height="5" fill="#3d2b20"/>
      <rect x="14" y="194" width="102" height="10" rx="2" fill="#4f3728"/>
      <rect x="28" y="182" width="48" height="12" rx="1.5" fill="#2b3a55"/>
      <rect x="34" y="172" width="40" height="10" rx="1.5" fill="#7c3e2b"/>
    </g>

    <!-- 中间与右侧木质旧书架 -->
    <g>
      <rect x="124" y="16" width="218" height="222" fill="#1d1410" stroke="#3c291d" stroke-width="4"/>
      <rect x="124" y="92" width="218" height="9" fill="url(#woodShelf)"/>
      <rect x="124" y="174" width="218" height="9" fill="url(#woodShelf)"/>
      {shelf_mid_top}
      {shelf_mid_bot}

      <rect x="354" y="16" width="146" height="222" fill="#1d1410" stroke="#3c291d" stroke-width="4"/>
      <rect x="354" y="92" width="146" height="9" fill="url(#woodShelf)"/>
      <rect x="354" y="174" width="146" height="9" fill="url(#woodShelf)"/>
      {shelf_r_top}
      {shelf_r_bot}
      <!-- 右书架小盆栽装饰 -->
      <g transform="translate(466, 72)">
        <path d="M 3 10 L 17 10 L 15 20 L 5 20 Z" fill="#8c5a3c"/>
        <ellipse cx="10" cy="10" rx="7" ry="2.2" fill="#5c3a24"/>
        <path d="M 10 9 Q 4 2 2 5 Q 6 9 10 9 Z" fill="#4d7c5f"/>
        <path d="M 10 9 Q 12 0 15 2 Q 14 7 10 9 Z" fill="#5b916f"/>
        <path d="M 10 9 Q 17 4 19 8 Q 14 10 10 9 Z" fill="#3f6a4f"/>
      </g>
    </g>

    <!-- 木质柜台 -->
    <rect x="0" y="226" width="520" height="88" fill="url(#counterWood)"/>
    <line x1="0" y1="227" x2="520" y2="227" stroke="#a4754b" stroke-width="1.5" opacity="0.55"/>
    <path d="M 10 256 Q 130 252 250 257 T 510 254" fill="none" stroke="#2c190e" stroke-width="1" opacity="0.35"/>
    <path d="M 0 282 Q 160 278 320 284 T 520 280" fill="none" stroke="#2c190e" stroke-width="1" opacity="0.28"/>

    <!-- 热茶杯（台灯旁） -->
    <g transform="translate(360, 198)">
      <ellipse cx="14" cy="36" rx="14" ry="4" fill="#1c110a" opacity="0.55"/>
      <path d="M 26 14 Q 36 14 36 22 Q 36 30 26 29" fill="none" stroke="#d6ccc2" stroke-width="3.2"/>
      <path d="M 2 10 L 26 10 L 24 33 Q 14 37 4 33 Z" fill="#efe6da" stroke="#b8a99a" stroke-width="1"/>
      <ellipse cx="14" cy="10" rx="12" ry="3.5" fill="#9c6644"/>
      <path class="steam1" d="M 10 6 Q 7 0 11 -6" fill="none" stroke="#fef3c7" stroke-width="1.8" stroke-linecap="round"/>
      <path class="steam2" d="M 18 5 Q 21 -2 17 -8" fill="none" stroke="#fef3c7" stroke-width="1.6" stroke-linecap="round"/>
    </g>

    <!-- 绿罩复古银行台灯（右侧） -->
    <g>
      <circle cx="430" cy="150" r="88" fill="url(#lampHalo)"/>
      <polygon points="384,142 468,142 496,268 252,268" fill="url(#lampCone)"/>
      <ellipse cx="445" cy="240" rx="34" ry="9" fill="#140c07" opacity="0.6"/>
      <ellipse cx="445" cy="236" rx="30" ry="8" fill="url(#brassGrad)"/>
      <ellipse cx="445" cy="231" rx="22" ry="5.5" fill="#b7833d"/>
      <path d="M 445 230 C 445 190, 456 155, 434 128" fill="none" stroke="url(#brassGrad)" stroke-width="6.5" stroke-linecap="round"/>
      <ellipse cx="426" cy="144" rx="24" ry="8" fill="#fef3c7" opacity="0.92"/>
      <path d="M 380 144 C 384 114, 412 106, 446 112 C 464 116, 474 128, 472 144 Z" fill="url(#lampShade)" stroke="#052e16" stroke-width="1.2"/>
      <path d="M 390 132 C 398 118, 418 114, 438 116" fill="none" stroke="#bbf7d0" stroke-width="2.2" opacity="0.45" stroke-linecap="round"/>
      <line x1="418" y1="145" x2="418" y2="176" stroke="#e9c46a" stroke-width="1.2"/>
      <circle cx="418" cy="178" r="3" fill="#f6d27a"/>
    </g>

    <!-- 精细黑猫店长后层：尾巴与躯干 -->
    <g>
      <g class="cat-tail">
        <path d="M 152 224 C 102 228, 78 196, 86 156 C 90 137, 108 134, 110 150 C 111 161, 104 176, 116 196 C 124 209, 140 212, 158 212" fill="#18151d" stroke="#0d0b10" stroke-width="1.5"/>
        <path d="M 94 200 C 83 182, 82 160, 91 146" fill="none" stroke="#93c5fd" stroke-width="1.4" opacity="0.34" stroke-linecap="round"/>
      </g>
      <path d="M 148 242 C 146 188, 178 164, 236 164 C 294 164, 322 188, 318 242 Z" fill="url(#furBody)" stroke="#0d0b10" stroke-width="1.5"/>
      <path d="M 152 220 C 154 192, 170 174, 192 168" fill="none" stroke="#93c5fd" stroke-width="1.3" opacity="0.28" stroke-linecap="round"/>
      <path d="M 314 220 C 312 192, 296 175, 274 169" fill="none" stroke="#fde68a" stroke-width="1.5" opacity="0.38" stroke-linecap="round"/>
      <path d="M 208 192 Q 222 214 236 196 Q 250 214 264 192 Q 256 220 236 226 Q 216 220 208 192 Z" fill="#2b2633" opacity="0.52"/>
    </g>

    <!-- 翻开的旧书（自然衔接猫身与前爪） -->
    <g>
      <polygon points="100,256 238,289 396,246 266,218" fill="#180e08" opacity="0.52"/>
      <path d="M 106 248 L 238 282 L 388 242 L 266 214 Z" fill="#5e2129" stroke="#2c0d12" stroke-width="1.4"/>
      <path d="M 118 244 Q 178 228 238 270 L 238 278 Q 176 238 114 249 Z" fill="#cbb999"/>
      <path d="M 118 244 Q 178 214 238 246 L 238 270 Q 178 230 118 244 Z" fill="url(#pageL)" stroke="#b6a07d" stroke-width="1"/>
      <path d="M 238 270 Q 308 232 376 239 L 380 244 Q 308 240 238 278 Z" fill="#b8a483"/>
      <path d="M 238 246 Q 308 212 376 239 L 238 270 Z" fill="url(#pageR)" stroke="#b6a07d" stroke-width="1"/>
      <g stroke="#8c7b65" stroke-width="0.9" opacity="0.32">
        <line x1="142" y1="238" x2="210" y2="251"/>
        <line x1="152" y1="233" x2="218" y2="246"/>
        <line x1="264" y1="241" x2="334" y2="230"/>
        <line x1="274" y1="248" x2="344" y2="236"/>
      </g>
      <path d="M 238 268 L 246 298 L 237 292 L 230 299 L 233 270 Z" fill="#be123c"/>
    </g>

    <!-- 精细黑猫店长前层：耳朵、软萌圆脸、眼睛、蝴蝶结、趴书前爪 -->
    <g>
      <!-- 左耳 -->
      <path d="M 184 118 C 172 86, 173 56, 187 51 C 199 47, 219 68, 229 90 Z" fill="url(#furHead)" stroke="#0b090e" stroke-width="1.6"/>
      <path d="M 189 107 C 182 86, 182 66, 189 62 C 196 58, 209 73, 218 92 Z" fill="url(#earInner)"/>
      <path d="M 192 98 L 201 92 M 194 87 L 203 83" stroke="#fbcfe8" stroke-width="1.3" opacity="0.45" stroke-linecap="round"/>
      <path d="M 176 96 C 173 76, 176 57, 186 52" fill="none" stroke="#93c5fd" stroke-width="1.4" opacity="0.34" stroke-linecap="round"/>

      <!-- 右耳 -->
      <path d="M 288 118 C 300 86, 299 56, 285 51 C 273 47, 253 68, 243 90 Z" fill="url(#furHead)" stroke="#0b090e" stroke-width="1.6"/>
      <path d="M 283 107 C 290 86, 290 66, 283 62 C 276 58, 263 73, 254 92 Z" fill="url(#earInner)"/>
      <path d="M 280 98 L 271 92 M 278 87 L 269 83" stroke="#fde68a" stroke-width="1.3" opacity="0.42" stroke-linecap="round"/>
      <path d="M 296 96 C 299 76, 296 57, 286 52" fill="none" stroke="#fde68a" stroke-width="1.6" opacity="0.46" stroke-linecap="round"/>

      <!-- 流畅软萌的大圆脸（去除突兀耳鼓包） -->
      <path d="M 170 144 C 169 106, 198 86, 236 86 C 274 86, 303 106, 302 144 C 305 152, 302 162, 295 166 C 287 185, 264 195, 236 195 C 208 195, 185 185, 177 166 C 170 162, 167 152, 170 144 Z" fill="url(#furHead)" stroke="#0b090e" stroke-width="1.6"/>
      <!-- 贴合轮廓的柔和双色边缘光 -->
      <path d="M 172 136 C 172 114, 184 98, 204 91" fill="none" stroke="#93c5fd" stroke-width="1.3" opacity="0.28" stroke-linecap="round"/>
      <path d="M 268 91 C 288 98, 300 114, 300 136 C 302 146, 301 157, 295 165" fill="none" stroke="#fde68a" stroke-width="1.6" opacity="0.42" stroke-linecap="round"/>
      <!-- 柔和额头反光 -->
      <ellipse cx="244" cy="100" rx="22" ry="7" fill="#6b6078" opacity="0.18"/>

      <!-- 脸颊柔雾腮红 -->
      <ellipse cx="195" cy="162" rx="14" ry="8" fill="url(#blush)"/>
      <ellipse cx="277" cy="162" rx="14" ry="8" fill="url(#blush)"/>

      <!-- 眼睛（随状态切换） -->
      {eyes_block}

      <!-- 鼻子与柔和 ω 嘴 -->
      <path d="M 230.5 159 C 230.5 156.5, 241.5 156.5, 241.5 159 C 241.5 162.2, 236 165, 236 165 C 236 165, 230.5 162.2, 230.5 159 Z" fill="#f497b6"/>
      <ellipse cx="234" cy="158.6" rx="2" ry="0.9" fill="#ffe4e6" opacity="0.8"/>
      <path d="M 223 168.5 Q 229.5 175 236 167.5 Q 242.5 175 249 168.5" fill="none" stroke="#e4e4e7" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>

      <!-- 纤细胡须 -->
      <g stroke="#cbd5e1" stroke-width="1.2" opacity="0.6" stroke-linecap="round" fill="none">
        <path d="M 192 162 Q 168 158 148 160"/>
        <path d="M 190 168 Q 165 168 144 174"/>
        <path d="M 193 174 Q 171 178 155 186"/>
      </g>
      <g stroke="#fef3c7" stroke-width="1.25" opacity="0.7" stroke-linecap="round" fill="none">
        <path d="M 280 162 Q 306 158 326 160"/>
        <path d="M 282 168 Q 309 168 330 174"/>
        <path d="M 279 174 Q 303 178 319 186"/>
      </g>

      <!-- 暗红丝绒项圈 + 立体蝴蝶结 + 金色铃铛 -->
      <path d="M 192 186 Q 236 205 280 186" fill="none" stroke="#9f1239" stroke-width="9" stroke-linecap="round"/>
      <path d="M 196 187 Q 236 203 276 187" fill="none" stroke="#fb7185" stroke-width="1.4" opacity="0.35" stroke-linecap="round"/>
      <path d="M 231 200 L 216 226 L 225 223 L 228 229 L 236 203 Z" fill="#881337"/>
      <path d="M 241 200 L 256 226 L 247 223 L 244 229 L 236 203 Z" fill="#9f1239"/>
      <path d="M 236 196 C 216 181, 198 188, 203 203 C 207 215, 224 208, 236 199 Z" fill="url(#ribbonGrad)" stroke="#4c0519" stroke-width="1"/>
      <path d="M 236 196 C 256 181, 274 188, 269 203 C 265 215, 248 208, 236 199 Z" fill="url(#ribbonGrad)" stroke="#4c0519" stroke-width="1"/>
      <path d="M 210 196 Q 222 194 232 197" stroke="#fda4af" stroke-width="1.2" opacity="0.45" fill="none"/>
      <path d="M 262 196 Q 250 194 240 197" stroke="#fda4af" stroke-width="1.2" opacity="0.45" fill="none"/>
      <ellipse cx="236" cy="197.5" rx="6" ry="5" fill="#be123c" stroke="#4c0519" stroke-width="1"/>
      <circle cx="236" cy="209" r="9.2" fill="url(#bellGrad)" stroke="#713f12" stroke-width="1.2"/>
      <circle cx="233" cy="205.5" r="2.6" fill="#fef9c3" opacity="0.9"/>
      <line x1="228.5" y1="212" x2="243.5" y2="212" stroke="#713f12" stroke-width="1.5" stroke-linecap="round"/>
      <circle cx="236" cy="214.2" r="2" fill="#451a03"/>

      <!-- 两只毛茸茸趴在书页上的前爪 -->
      <g>
        <ellipse cx="198" cy="244" rx="22" ry="6" fill="#18100a" opacity="0.42"/>
        <ellipse cx="272" cy="244" rx="22" ry="6" fill="#18100a" opacity="0.42"/>
        <path d="M 178 232 C 178 216, 198 214, 214 222 C 221 226, 222 238, 214 243 C 201 247, 180 245, 178 232 Z" fill="url(#furBody)" stroke="#0d0b10" stroke-width="1.4"/>
        <path d="M 189 233 Q 189 240 190 244 M 200 232 Q 200 240 200 245 M 211 233 Q 210 240 208 243" stroke="#524961" stroke-width="1.4" stroke-linecap="round"/>
        <path d="M 294 232 C 294 216, 274 214, 258 222 C 251 226, 250 238, 258 243 C 271 247, 292 245, 294 232 Z" fill="url(#furBody)" stroke="#0d0b10" stroke-width="1.4"/>
        <path d="M 283 233 Q 283 240 282 244 M 272 232 Q 272 240 272 245 M 261 233 Q 262 240 264 243" stroke="#92632b" stroke-width="1.4" opacity="0.7" stroke-linecap="round"/>
      </g>
    </g>

    <!-- 空气漂浮微尘粒子 -->
    <g fill="#fef3c7">
      <circle class="mote" cx="322" cy="140" r="1.6"/>
      <circle class="mote" cx="348" cy="176" r="1.2" style="animation-delay:0.7s;"/>
      <circle class="mote" cx="378" cy="158" r="1.8" style="animation-delay:1.4s;"/>
      <circle class="mote" cx="404" cy="192" r="1.3" style="animation-delay:0.3s;"/>
      <circle class="mote" cx="312" cy="198" r="1.1" style="animation-delay:1.8s;"/>
    </g>

    <!-- 独立底栏（不遮挡红色书签与画面） -->
    <g>
      <rect x="0" y="314" width="520" height="30" fill="#18151c"/>
      <line x1="0" y1="314" x2="520" y2="314" stroke="#ffffff" stroke-opacity="0.1"/>
      <circle cx="20" cy="329" r="4" fill="{'#fbbf24' if is_sleep else '#3fb950'}"/>
      <text x="31" y="333" class="mono" font-size="11.5" fill="#f5efe6">许杏玖 · {mood_label}</text>
      <text x="504" y="333" text-anchor="end" class="mono" font-size="11" fill="#a8a29e">自动更新 {updated}</text>
    </g>

    <!-- 外框描边 -->
    <rect x="0.75" y="0.75" width="518.5" height="342.5" rx="11.5" fill="none" stroke="{frame_stroke}" stroke-width="1.5"/>
  </g>
</svg>
'''


def render_hero(m: dict, dark: bool) -> str:
    if dark:
        bg, border, ink, sub, accent, ok = "#1c1917", "#30363d", "#f5efe6", "#a8a29e", "#f472b6", "#3fb950"
    else:
        bg, border, ink, sub, accent, ok = "#fdfaf3", "#d0d7de", "#292524", "#78716c", "#db2777", "#1a7f37"

    status = "深夜营业中" if m["is_night"] else "白日整理书架"
    created = html.escape(m["created_date"] or "2026-07-20")
    card_no = created[5:].replace("-", "") if len(created) == 10 else "0720"
    updated = html.escape(m["updated_date"])
    mood = html.escape(m["mood"])

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 198" width="860" height="198" role="img" aria-label="旧书店借书卡">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Courier New", monospace; }}
    @keyframes pulse {{ 0%,100%{{opacity:1;}} 50%{{opacity:.3;}} }}
    .dot {{ animation: pulse 1.8s ease-in-out infinite; }}
  </style>
  <rect x="0" y="0" width="860" height="198" rx="10" fill="{bg}"/>
  <rect x="14" y="14" width="832" height="170" rx="5" fill="none" stroke="{border}" stroke-width="1.5"/>
  <line x1="14" y1="54" x2="846" y2="54" stroke="{border}" stroke-width="1"/>
  <line x1="14" y1="146" x2="846" y2="146" stroke="{border}" stroke-width="1"/>
  <text x="32" y="39" class="mono" font-size="13" font-weight="600" fill="{sub}">LIBRARY CARD · 旧书店借阅档案 NO.{card_no}</text>
  <circle cx="696" cy="34" r="5" fill="{ok}" class="dot"/>
  <text x="710" y="39" class="mono" font-size="13" font-weight="600" fill="{ink}">{status}</text>
  <text x="32" y="99" font-size="38" font-weight="700" font-family="system-ui, -apple-system, 'Segoe UI', sans-serif" fill="{ink}">季怡 / Aston-x</text>
  <text x="32" y="129" font-size="15" font-family="system-ui, -apple-system, 'Segoe UI', sans-serif" fill="{sub}">白天写东西，晚上收拾摊子 · 店长许杏玖代班中</text>
  <g transform="translate(718, 69) rotate(-7)">
    <rect x="0" y="0" width="98" height="60" rx="6" fill="none" stroke="{accent}" stroke-width="2.4" opacity="0.9"/>
    <rect x="5" y="5" width="88" height="50" rx="3" fill="none" stroke="{accent}" stroke-width="1" opacity="0.65"/>
    <text x="49" y="27" text-anchor="middle" font-size="13" font-weight="700" fill="{accent}">店长代班</text>
    <text x="49" y="46" text-anchor="middle" font-size="15" font-weight="700" fill="{accent}">许杏玖</text>
  </g>
  <text x="32" y="171" class="mono" font-size="13" fill="{sub}">状态：<tspan font-weight="600" fill="{ink}">{mood}</tspan></text>
  <text x="470" y="171" class="mono" font-size="13" fill="{sub}">馆藏：<tspan font-weight="600" fill="{ink}">{m['public_repos']} 册</tspan></text>
  <text x="690" y="171" class="mono" font-size="13" fill="{sub}">星标：<tspan font-weight="600" fill="{ink}">{m['total_stars']}</tspan></text>
</svg>
'''


def render_receipt(m: dict, dark: bool) -> str:
    outer_bg = "#0d1117" if dark else "#ffffff"
    paper = "#faf7f0"
    stroke = "#30363d" if dark else "#d6d3d1"
    ink = "#292524"
    sub = "#78716c"
    accent = "#be123c"
    updated = html.escape(m["updated_date"])
    created_date = m.get("created_date") or ""
    open_days = "—"
    if created_date:
        try:
            open_dt = dt.date.fromisoformat(created_date)
            open_days = f"{max(1, (dt.datetime.now(TZ_CN).date() - open_dt).days)} 天"
        except ValueError:
            open_days = "—"
    last_touch = "今天" if m["days_since_push"] == 0 else (f"{m['days_since_push']} 天前" if m["days_since_push"] < 999 else "待记录")

    bars = [3, 1, 4, 2, 1, 5, 2, 3, 1, 4, 2, 3, 1, 5, 2, 3, 2, 4, 1, 3, 5, 2, 3, 1, 4, 2, 3, 4]
    bx = 0
    bar_rects = []
    for i, w in enumerate(bars):
        bar_rects.append(f'<rect x="{bx}" y="0" width="{w}" height="24"/>')
        bx += w + (3 if i % 2 == 0 else 2)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 278" width="300" height="278" role="img" aria-label="旧书店结算小票">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Courier New", monospace; }}
  </style>
  <rect width="300" height="278" fill="{outer_bg}"/>
  <polygon points="10,10 24,4 38,10 52,4 66,10 80,4 94,10 108,4 122,10 136,4 150,10 164,4 178,10 192,4 206,10 220,4 234,10 248,4 262,10 276,4 290,10 290,264 276,270 262,264 248,270 234,264 220,270 206,264 192,270 178,264 164,270 150,264 136,270 122,264 108,270 94,264 80,270 66,264 52,270 38,264 24,270 10,264" fill="{paper}" stroke="{stroke}" stroke-width="1"/>
  <g class="mono" fill="{ink}" font-size="12">
    <text x="150" y="34" text-anchor="middle" font-weight="700" font-size="14">旧书店深夜结算小票</text>
    <text x="150" y="51" text-anchor="middle" fill="{sub}" font-size="11.5">ASTON-X · BOOKSHOP</text>
    <line x1="26" y1="62" x2="274" y2="62" stroke="#a8a29e" stroke-dasharray="3 3"/>
    <text x="28" y="84">馆藏仓库</text><text x="272" y="84" text-anchor="end" font-weight="700">{m['public_repos']}</text>
    <text x="28" y="105">收获星标</text><text x="272" y="105" text-anchor="end" font-weight="700">{m['total_stars']}</text>
    <text x="28" y="126">进店关注</text><text x="272" y="126" text-anchor="end" font-weight="700">{m['followers']}</text>
    <text x="28" y="147">建店天数</text><text x="272" y="147" text-anchor="end" font-weight="700">{open_days}</text>
    <text x="28" y="168">最近理架</text><text x="272" y="168" text-anchor="end" font-weight="700">{last_touch}</text>
    <line x1="26" y1="181" x2="274" y2="181" stroke="#a8a29e" stroke-dasharray="3 3"/>
    <text x="28" y="203" font-weight="700">应付金额</text>
    <text x="272" y="203" text-anchor="end" font-weight="700" fill="{accent}">1 颗 Star</text>
    <g transform="translate(74, 216)" fill="{ink}">
      {''.join(bar_rects)}
    </g>
    <text x="150" y="254" text-anchor="middle" fill="{sub}" font-size="11.5">谢谢光临 · 欢迎常来</text>
  </g>
</svg>
'''


def update_cat_status_svg(m: dict) -> bool:
    """原地更新 assets/cat__dark.svg 底栏的状态点颜色与文案，不改动画面与动画。"""
    cat_path = ASSETS_DIR / "cat__dark.svg"
    if not cat_path.is_file():
        print(f"Skip missing {cat_path}")
        return False

    content = cat_path.read_text(encoding="utf-8")
    dot_color = "#fbbf24" if m.get("mood_code") == "sleep" else "#3fb950"
    mood_label = html.escape(m.get("mood", "精力满满 · 刚理完书架"))

    new_content = re.sub(
        r'(<circle\s+class="status-dot"[^>]*\bfill=")[^"]*(")',
        rf"\g<1>{dot_color}\g<2>",
        content,
        count=1,
    )
    new_content = re.sub(
        r"许杏玖 · [^<]*",
        f"许杏玖 · {mood_label}",
        new_content,
        count=1,
    )
    new_content = re.sub(
        r'\s*<text[^>]*>自动更新 \d{4}-\d{2}-\d{2}</text>',
        "",
        new_content,
        count=1,
    )
    if new_content != content:
        cat_path.write_text(new_content, encoding="utf-8")
    return True


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    metrics = fetch_metrics()
    (ASSETS_DIR / "hero-dark.svg").write_text(render_hero(metrics, True), encoding="utf-8")
    (ASSETS_DIR / "hero-light.svg").write_text(render_hero(metrics, False), encoding="utf-8")
    (ASSETS_DIR / "receipt-dark.svg").write_text(render_receipt(metrics, True), encoding="utf-8")
    (ASSETS_DIR / "receipt-light.svg").write_text(render_receipt(metrics, False), encoding="utf-8")
    update_cat_status_svg(metrics)
    (ASSETS_DIR / "stats.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Updated SVGs for {USERNAME}: repos={metrics['public_repos']} stars={metrics['total_stars']} followers={metrics['followers']}")


if __name__ == "__main__":
    main()
