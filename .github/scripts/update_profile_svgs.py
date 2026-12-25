#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""根据 GitHub API 生成主页 README 所需的深浅主题 SVG 资源（零第三方依赖）。

生成文件（全部透明外背景，适配任意 GitHub 主题）：
  - assets/hero-dark.svg / assets/hero-light.svg
  - assets/showcase-dark.svg / assets/showcase-light.svg（融合 cat__dark.svg 与高清小票）
  - assets/project-xxj-dark.svg / assets/project-xxj-light.svg
  - assets/project-eh-dark.svg / assets/project-eh-light.svg
  - assets/stats.json
同时原地维护 assets/cat__dark.svg 底栏的状态点颜色与文案（不覆盖画面与动画）。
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

FONT_SANS = 'system-ui, -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
FONT_MONO = 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Courier New", monospace'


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
    latest_push = ""
    latest_repo = ""
    for r in public_repos:
        pushed = r.get("pushed_at") or ""
        if pushed > latest_push:
            latest_push = pushed
            latest_repo = r.get("name") or ""

    now_cn = dt.datetime.now(TZ_CN)
    created_date = (user.get("created_at") or "")[:10]
    days_since_push = 999
    if latest_push:
        try:
            pushed_dt = dt.datetime.fromisoformat(latest_push.replace("Z", "+00:00"))
            days_since_push = max(0, (now_cn - pushed_dt.astimezone(TZ_CN)).days)
        except ValueError:
            days_since_push = 0

    open_days = "—"
    if created_date:
        try:
            open_dt = dt.date.fromisoformat(created_date)
            open_days = f"{max(1, (now_cn.date() - open_dt).days)} 天"
        except ValueError:
            open_days = "—"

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
        "latest_repo": latest_repo,
        "days_since_push": days_since_push,
        "open_days": open_days,
        "mood_code": mood_code,
        "mood": mood,
        "created_date": created_date,
        "is_night": now_cn.hour >= 20 or now_cn.hour < 6,
    }


def _extract_cat_image_href() -> str:
    """从用户指定的 assets/cat__dark.svg 中无损提取内嵌图像 data URI。"""
    cat_path = ASSETS_DIR / "cat__dark.svg"
    if not cat_path.is_file():
        raise FileNotFoundError(f"Missing required asset: {cat_path}")
    text = cat_path.read_text(encoding="utf-8")
    m = re.search(r'<image[^>]*\bhref="(data:image/[^"]+)"', text)
    if not m:
        raise ValueError("No embedded data:image href found in assets/cat__dark.svg")
    return m.group(1)


def update_cat_status_svg(m: dict) -> bool:
    """原地更新 assets/cat__dark.svg 底栏状态点与文案，绝不改动原画面。"""
    cat_path = ASSETS_DIR / "cat__dark.svg"
    if not cat_path.is_file():
        return False
    content = cat_path.read_text(encoding="utf-8")
    dot_color = "#fbbf24" if m.get("mood_code") == "sleep" else "#4fb272"
    mood_label = html.escape(m.get("mood", "精力满满 · 刚理完书架"))
    new_content = re.sub(
        r'(<circle\s+class="status-dot"[^>]*\bfill=")[^"]*(")',
        rf"\g<1>{dot_color}\g<2>",
        content,
        count=1,
    )
    new_content = re.sub(r"许杏玖 · [^<]*", f"许杏玖 · {mood_label}", new_content, count=1)
    new_content = re.sub(r'\s*<text[^>]*>自动更新 \d{4}-\d{2}-\d{2}</text>', "", new_content, count=1)
    if new_content != content:
        cat_path.write_text(new_content, encoding="utf-8")
    return True


def render_hero(m: dict, dark: bool) -> str:
    """旧书店暖金琥珀借书卡（透明外背景、无刺眼霓虹色）。"""
    if dark:
        bg1, bg2 = "#211c18", "#171311"
        border, inner_line, corner = "#453a30", "#3a3027", "#c9a05d"
        ink, sub, gold, stamp, ok = "#f5ede0", "#ab9c8b", "#e3b86e", "#cb4d57", "#4fb272"
    else:
        bg1, bg2 = "#fcf9f2", "#f3ece0"
        border, inner_line, corner = "#d5c7b2", "#dfd4c1", "#a3742d"
        ink, sub, gold, stamp, ok = "#2a211b", "#76675a", "#9f6c22", "#a8323c", "#2d7d4b"

    status = "深夜营业中" if m["is_night"] else "白日整理书架"
    created = m.get("created_date") or "2026-07-20"
    card_no = created[5:].replace("-", "") if len(created) == 10 else "0720"
    mood = html.escape(m["mood"])
    dot_color = "#e5a93e" if m["mood_code"] == "sleep" else ok

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 166" width="880" height="166" role="img" aria-label="旧书店借书卡">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @keyframes pulse {{ 0%,100%{{opacity:1;}} 50%{{opacity:.38;}} }}
      .dot {{ animation: pulse 2.2s ease-in-out infinite; }}
    </style>
    <linearGradient id="heroBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
    <linearGradient id="heroGlow" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{gold}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{gold}" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="{gold}" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="878" height="164" rx="14" fill="url(#heroBg)" stroke="{border}" stroke-width="1"/>
  <rect x="12" y="12" width="856" height="142" rx="9" fill="none" stroke="{inner_line}" stroke-width="1"/>
  <rect x="12" y="45" width="856" height="1" fill="url(#heroGlow)"/>
  <line x1="12" y1="122" x2="868" y2="122" stroke="{inner_line}" stroke-width="1"/>

  <!-- 复古四角装饰 -->
  <g fill="none" stroke="{corner}" stroke-width="1.6" stroke-linecap="square" opacity="0.65">
    <path d="M 12 24 L 12 12 L 24 12"/>
    <path d="M 856 12 L 868 12 L 868 24"/>
    <path d="M 12 142 L 12 154 L 24 154"/>
    <path d="M 856 154 L 868 154 L 868 142"/>
  </g>

  <!-- 顶栏档案号与状态 -->
  <text x="30" y="34" class="mono" font-size="12" font-weight="600" letter-spacing="1.2" fill="{sub}">LIBRARY CARD · NO.{card_no}</text>
  <circle cx="754" cy="29.5" r="4.2" fill="{dot_color}" class="dot"/>
  <text x="767" y="34" class="sans" font-size="12.5" font-weight="600" fill="{ink}">{status}</text>

  <!-- 主标题与副标题 -->
  <text x="30" y="84" class="sans" font-size="32" font-weight="700" fill="{ink}">季怡 <tspan font-weight="400" fill="{gold}">/</tspan> Aston-x</text>
  <text x="30" y="108" class="sans" font-size="13.5" fill="{sub}">白天写东西，晚上收拾摊子 · 柜台由黑猫娘许杏玖代班</text>

  <!-- 朱砂双框印章 -->
  <g transform="translate(744, 57) rotate(-6)">
    <rect x="0" y="0" width="96" height="54" rx="5" fill="{stamp}" fill-opacity="0.08" stroke="{stamp}" stroke-width="2"/>
    <rect x="4" y="4" width="88" height="46" rx="3" fill="none" stroke="{stamp}" stroke-width="0.9" opacity="0.72"/>
    <text x="48" y="24" text-anchor="middle" class="sans" font-size="11.5" font-weight="700" letter-spacing="2" fill="{stamp}">店长代班</text>
    <text x="48" y="42" text-anchor="middle" class="sans" font-size="14" font-weight="700" letter-spacing="3" fill="{stamp}">许杏玖</text>
  </g>

  <!-- 底部档案数据 -->
  <text x="30" y="143" class="sans" font-size="12.5" fill="{sub}">状态 <tspan font-weight="600" fill="{ink}">{mood}</tspan></text>
  <text x="546" y="143" class="sans" font-size="12.5" fill="{sub}">馆藏 <tspan class="mono" font-weight="700" fill="{gold}">{m['public_repos']}</tspan> 册</text>
  <text x="738" y="143" class="sans" font-size="12.5" fill="{sub}">星标 <tspan class="mono" font-weight="700" fill="{gold}">{m['total_stars']}</tspan> 颗</text>
</svg>
'''


def render_showcase(m: dict, dark: bool) -> str:
    """融合用户指定的许杏玖猫娘图 + 高清复古纸质小票（单张透明外背景 SVG，彻底告别 GitHub 表格灰框）。"""
    img_href = _extract_cat_image_href()
    mood_label = html.escape(m.get("mood", "精力满满 · 刚理完书架"))
    dot_color = "#e5a93e" if m.get("mood_code") == "sleep" else "#4fb272"
    last_touch = "今天" if m["days_since_push"] == 0 else (f"{m['days_since_push']} 天前" if m["days_since_push"] < 999 else "待记录")
    open_days = html.escape(m.get("open_days", "—"))

    cat_border = "#3d332c" if dark else "#cbbca4"
    paper_stroke = "#dfd5c3" if dark else "#cfc2ac"
    shadow_op = "0.42" if dark else "0.18"

    # 清晰宽版锯齿小票（width=292, height=332）
    top_pts = " ".join(f"{x},{0 if (i % 2 == 1) else 7}" for i, x in enumerate(range(0, 293, 14)))
    bot_pts = " ".join(f"{x},{324 if (i % 2 == 0) else 331}" for i, x in enumerate(range(292, -1, -14)))
    receipt_poly = f"{top_pts} {bot_pts}"

    bars = [3, 1, 4, 2, 1, 5, 2, 3, 1, 4, 2, 3, 1, 5, 2, 3, 2, 4, 1, 3, 5, 2, 3, 1, 4, 2, 3, 4]
    bx = 0
    bar_rects = []
    for i, w in enumerate(bars):
        bar_rects.append(f'<rect x="{bx}" y="0" width="{w}" height="28"/>')
        bx += w + (3 if i % 2 == 0 else 2)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 364" width="880" height="364" role="img" aria-label="旧书店许杏玖猫娘店长与深夜结算小票">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      @keyframes lampPulse {{ 0%, 100% {{ opacity: 0.22; }} 50% {{ opacity: 0.40; }} }}
      @keyframes moteFloat {{ 0%, 100% {{ opacity: 0.14; transform: translate(0px, 0px); }} 50% {{ opacity: 0.88; transform: translate(-3px, -9px); }} }}
      @keyframes starTwinkle {{ 0%, 100% {{ opacity: 0.25; transform: scale(0.85); }} 50% {{ opacity: 1; transform: scale(1.15); }} }}
      @keyframes steamRise {{ 0% {{ opacity: 0; transform: translateY(4px); }} 45% {{ opacity: 0.42; }} 100% {{ opacity: 0; transform: translateY(-14px); }} }}
      @keyframes dotPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.42; }} }}
      .lamp-glow {{ animation: lampPulse 4.2s ease-in-out infinite; }}
      .mote {{ animation: moteFloat 3.8s ease-in-out infinite; }}
      .twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 2.8s ease-in-out infinite; }}
      .steam1 {{ animation: steamRise 3.0s ease-in-out infinite; }}
      .steam2 {{ animation: steamRise 3.0s ease-in-out 1.4s infinite; }}
      .status-dot {{ animation: dotPulse 2.4s ease-in-out infinite; }}
    </style>

    <clipPath id="catCardClip">
      <rect x="0" y="0" width="538" height="346" rx="14"/>
    </clipPath>
    <clipPath id="catArtClip">
      <rect x="0" y="0" width="538" height="314"/>
    </clipPath>
    <radialGradient id="lampAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fde68a" stop-opacity="0.72"/>
      <stop offset="48%" stop-color="#f59e0b" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#181310" stop-opacity="0"/>
      <stop offset="100%" stop-color="#181310" stop-opacity="0.62"/>
    </linearGradient>
    <linearGradient id="barBg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#201a16"/>
      <stop offset="100%" stop-color="#16120f"/>
    </linearGradient>
    <linearGradient id="paperGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fcf8ef"/>
      <stop offset="100%" stop-color="#f0e7d6"/>
    </linearGradient>
    <filter id="softShadow" x="-12%" y="-12%" width="128%" height="128%">
      <feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#000000" flood-opacity="{shadow_op}"/>
    </filter>
  </defs>

  <!-- 左侧：用户指定的许杏玖猫娘店长卡片（保留原画质与全部动效） -->
  <g transform="translate(8, 9)" filter="url(#softShadow)">
    <g clip-path="url(#catCardClip)">
      <g clip-path="url(#catArtClip)">
        <image href="{img_href}" x="0" y="0" width="538" height="314" preserveAspectRatio="xMidYMid slice"/>
        <circle class="lamp-glow" cx="478" cy="176" r="108" fill="url(#lampAura)"/>
        <g fill="#fef9c3">
          <circle class="twinkle" cx="50" cy="34" r="1.5"/>
          <circle class="twinkle" cx="31" cy="72" r="1.1" style="animation-delay:0.9s;"/>
          <circle class="twinkle" cx="86" cy="96" r="1.2" style="animation-delay:1.6s;"/>
        </g>
        <g stroke="#fff8e7" stroke-linecap="round" fill="none">
          <path class="steam1" d="M 416 206 Q 411 196 417 186" stroke-width="1.8"/>
          <path class="steam2" d="M 426 204 Q 431 194 425 184" stroke-width="1.6"/>
        </g>
        <g fill="#fde68a">
          <circle class="mote" cx="376" cy="152" r="1.6"/>
          <circle class="mote" cx="408" cy="184" r="1.3" style="animation-delay:0.7s;"/>
          <circle class="mote" cx="436" cy="166" r="1.8" style="animation-delay:1.4s;"/>
          <circle class="mote" cx="360" cy="196" r="1.2" style="animation-delay:0.4s;"/>
          <circle class="mote" cx="149" cy="158" r="1.5" style="animation-delay:1.9s;"/>
        </g>
        <rect x="0" y="294" width="538" height="20" fill="url(#bottomFade)"/>
      </g>
      <!-- 高清底栏（无更新时间） -->
      <rect x="0" y="314" width="538" height="32" fill="url(#barBg)"/>
      <line x1="0" y1="314" x2="538" y2="314" stroke="#e2b76d" stroke-opacity="0.16"/>
      <circle class="status-dot" cx="22" cy="330" r="4.2" fill="{dot_color}"/>
      <text x="34" y="334.5" class="sans" font-size="12.5" font-weight="500" fill="#f5ede0">许杏玖 · {mood_label}</text>
      <text x="520" y="334.5" text-anchor="end" class="sans" font-size="11.5" fill="#a89a88">柜台代班中</text>
      <rect x="0.75" y="0.75" width="536.5" height="344.5" rx="13.5" fill="none" stroke="{cat_border}" stroke-width="1.4"/>
    </g>
  </g>

  <!-- 右侧：微倾复古热敏小票（透明外底、清晰锐利、带柔和落影） -->
  <g transform="translate(572, 16) rotate(1.1 146 165)" filter="url(#softShadow)">
    <polygon points="{receipt_poly}" fill="url(#paperGrad)" stroke="{paper_stroke}" stroke-width="1"/>
    <!-- 顶部极细朱砂装饰条 -->
    <rect x="24" y="20" width="244" height="2" fill="#b23a48" opacity="0.75"/>

    <text x="146" y="47" text-anchor="middle" class="sans" font-size="16" font-weight="700" fill="#2a211b">旧书店深夜结算小票</text>
    <text x="146" y="65" text-anchor="middle" class="mono" font-size="11" letter-spacing="1.4" fill="#827464">ASTON-X · BOOKSHOP</text>

    <line x1="24" y1="78" x2="268" y2="78" stroke="#b9aa96" stroke-width="1" stroke-dasharray="3.5 3.5"/>

    <g class="sans" font-size="13.5" fill="#3a2f26">
      <text x="26" y="106">馆藏仓库</text>
      <text x="266" y="106" text-anchor="end" class="mono" font-weight="700">{m['public_repos']}</text>

      <text x="26" y="132">收获星标</text>
      <text x="266" y="132" text-anchor="end" class="mono" font-weight="700">{m['total_stars']}</text>

      <text x="26" y="158">进店关注</text>
      <text x="266" y="158" text-anchor="end" class="mono" font-weight="700">{m['followers']}</text>

      <text x="26" y="184">建店天数</text>
      <text x="266" y="184" text-anchor="end" class="mono" font-weight="700">{open_days}</text>

      <text x="26" y="210">最近理架</text>
      <text x="266" y="210" text-anchor="end" font-weight="700">{last_touch}</text>
    </g>

    <line x1="24" y1="226" x2="268" y2="226" stroke="#b9aa96" stroke-width="1" stroke-dasharray="3.5 3.5"/>

    <text x="26" y="253" class="sans" font-size="14" font-weight="700" fill="#2a211b">应付金额</text>
    <text x="266" y="253" text-anchor="end" class="sans" font-size="14.5" font-weight="700" fill="#b23a48">1 颗 Star</text>

    <!-- 中间空白处淡红圆章（不遮挡数字） -->
    <g transform="translate(148, 172) rotate(-13)" opacity="0.52">
      <circle cx="0" cy="0" r="20" fill="none" stroke="#b23a48" stroke-width="1.5"/>
      <circle cx="0" cy="0" r="16.5" fill="none" stroke="#b23a48" stroke-width="0.7"/>
      <text x="0" y="4.5" text-anchor="middle" class="sans" font-size="11" font-weight="700" fill="#b23a48">已收</text>
    </g>

    <!-- 条形码 -->
    <g transform="translate(68, 268)" fill="#2a211b">
      {''.join(bar_rects)}
    </g>
    <text x="146" y="313" text-anchor="middle" class="sans" font-size="11.5" fill="#7c6e5f">谢谢光临 · 欢迎常来</text>
  </g>
</svg>
'''


def render_project_card(title: str, desc_line1: str, desc_line2: str, accent: str, dark: bool) -> str:
    """高质感项目卡片（无表格边框、清晰中文排版、无技术栈与版本号）。"""
    if dark:
        bg1, bg2 = "#1f1b17", "#171412"
        border, ink, sub = "#3c322a", "#f4ecdc", "#b5a695"
    else:
        bg1, bg2 = "#fcf9f2", "#f4ede1"
        border, ink, sub = "#d5c7b2", "#2a211b", "#6f6154"

    t = html.escape(title)
    d1 = html.escape(desc_line1)
    d2 = html.escape(desc_line2)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 432 114" width="432" height="114" role="img" aria-label="{t}">
  <defs>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
    </style>
    <linearGradient id="cbg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="430.5" height="112.5" rx="12" fill="url(#cbg)" stroke="{border}" stroke-width="1.2"/>
  <rect x="1" y="20" width="3.5" height="74" rx="1.75" fill="{accent}"/>
  <text x="24" y="40" class="sans" font-size="18" font-weight="700" fill="{ink}">{t}</text>
  <text x="408" y="38" text-anchor="end" class="sans" font-size="15" font-weight="600" fill="{accent}">↗</text>
  <text x="24" y="68" class="sans" font-size="13" fill="{sub}">{d1}</text>
  <text x="24" y="90" class="sans" font-size="13" fill="{sub}">{d2}</text>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    metrics = fetch_metrics()
    update_cat_status_svg(metrics)

    (ASSETS_DIR / "hero-dark.svg").write_text(render_hero(metrics, True), encoding="utf-8")
    (ASSETS_DIR / "hero-light.svg").write_text(render_hero(metrics, False), encoding="utf-8")
    (ASSETS_DIR / "showcase-dark.svg").write_text(render_showcase(metrics, True), encoding="utf-8")
    (ASSETS_DIR / "showcase-light.svg").write_text(render_showcase(metrics, False), encoding="utf-8")

    (ASSETS_DIR / "project-xxj-dark.svg").write_text(
        render_project_card(
            "许杏玖",
            "住在旧书店里的黑猫娘聊天伙伴，",
            "有自己的作息、心情和慢慢记事的脑袋。",
            "#cb4d57",
            True,
        ),
        encoding="utf-8",
    )
    (ASSETS_DIR / "project-xxj-light.svg").write_text(
        render_project_card(
            "许杏玖",
            "住在旧书店里的黑猫娘聊天伙伴，",
            "有自己的作息、心情和慢慢记事的脑袋。",
            "#a8323c",
            False,
        ),
        encoding="utf-8",
    )
    (ASSETS_DIR / "project-eh-dark.svg").write_text(
        render_project_card(
            "EH-kit",
            "给各种 AI 编程助手立规矩的轻量套件，",
            "一处写好同步到各端，危险操作先拦一手。",
            "#e3b86e",
            True,
        ),
        encoding="utf-8",
    )
    (ASSETS_DIR / "project-eh-light.svg").write_text(
        render_project_card(
            "EH-kit",
            "给各种 AI 编程助手立规矩的轻量套件，",
            "一处写好同步到各端，危险操作先拦一手。",
            "#9f6c22",
            False,
        ),
        encoding="utf-8",
    )

    (ASSETS_DIR / "stats.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Updated SVGs for {USERNAME}: repos={metrics['public_repos']} stars={metrics['total_stars']} followers={metrics['followers']}")


if __name__ == "__main__":
    main()
