#!/usr/bin/env python3
"""Shared page shell for the site: Enlightenment visual system, bilingual with a language toggle.

Bilingual convention: every human-readable string is written twice, as sibling elements
with lang="en" and lang="zh-Hans". site.css hides the inactive language; site.js switches
it and remembers the choice. Elements that must always show both languages (navigation,
section rail labels) carry the class "both". Chinese text never appears outside a
lang="zh-Hans" element; scripts/verify_deployment.py enforces that rule.
"""
from __future__ import annotations

import html

SITE_URL = "https://yangxiaoshawn.github.io"
FONTS_ET = (
    "https://fonts.googleapis.com/css2?family=Libre+Baskerville:ital,wght@0,400;0,700;1,400"
    "&family=Noto+Serif+SC:wght@400;600&display=swap"
)
FONTS_TROVE = (
    "https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600"
    "&family=Barlow+Condensed:wght@500;600&family=Noto+Sans+SC:wght@400;700&display=swap"
)
YEAR = "2026"

# key, path from site root, English label, Chinese label
NAV = (
    ("home", "", "Home", "主页"),
    ("economics-2030", "economics-2030/", "Economics 2030", "经济学 2030"),
    ("courses", "courses/", "Professional Courses", "职业课程"),
    ("research-bank", "replications/", "Research Bank", "研究库"),
    ("research", "research/", "Individual Research", "独立研究"),
    ("trove-quant", "trove-quant/", "Trove Quant", "崇文量化"),
    ("enlightenment", "enlightenment/", "Enlightenment Technologies", "启蒙运动科技"),
)

# Runs before first paint so the page never flashes the wrong language.
LANG_BOOT = (
    "<script>(function(){try{var d=document.documentElement,l=localStorage.getItem('yx-lang');"
    "if(l!=='en'&&l!=='zh'){l=(navigator.language||'').toLowerCase().indexOf('zh')===0?'zh':'en';}"
    "d.setAttribute('data-lang',l);if(l==='zh'){d.lang='zh-Hans';}}catch(e){}})();</script>"
)


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def bi(en: str, zh: str, tag: str = "span", cls: str = "", attrs: str = "") -> str:
    """Two sibling elements, one per language. en and zh are HTML (escape before passing)."""
    c = f' class="{cls}"' if cls else ""
    a = f" {attrs}" if attrs else ""
    return f'<{tag}{c}{a} lang="en">{en}</{tag}><{tag}{c}{a} lang="zh-Hans">{zh}</{tag}>'


def bt(en: str, zh: str, tag: str = "span", cls: str = "") -> str:
    """Like bi() but escapes plain-text input."""
    return bi(esc(en), esc(zh), tag, cls)


def both(en: str, zh: str, cls: str = "") -> str:
    """Both languages always visible (navigation, rail labels). Plain-text input."""
    extra = f" {cls}" if cls else ""
    return (
        f'<span class="both b-en{extra}" lang="en">{esc(en)}</span>'
        f'<span class="both b-zh{extra}" lang="zh-Hans">{esc(zh)}</span>'
    )


def rail(numeral: str, en: str, zh: str) -> str:
    """Left-hand section label in the brand's two-column layout: numeral, Chinese, English."""
    return (
        f'<div class="sec-rail"><span class="sec-num">{esc(numeral)}</span>'
        f'<span class="both sec-zh" lang="zh-Hans">{esc(zh)}</span>'
        f'<span class="both sec-en" lang="en">{esc(en)}</span></div>'
    )


def section(numeral: str, en: str, zh: str, body: str, sid: str = "", cls: str = "") -> str:
    i = f' id="{sid}"' if sid else ""
    c = f" {cls}" if cls else ""
    return f'<section class="sec{c}"{i}><div class="wrap sec-grid">{rail(numeral, en, zh)}<div class="sec-body">{body}</div></div></section>'


def crumbs(prefix: str, items: list[tuple[str, str, str]]) -> str:
    """items: (href relative to site root or '' for current page, en, zh)."""
    parts = []
    for href, en, zh in items:
        label = bt(en, zh)
        parts.append(f'<a href="{prefix}{href}">{label}</a>' if href is not None and href != "#" else f"<span>{label}</span>")
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="crumb-sep" aria-hidden="true">/</span>'.join(parts) + "</nav>"


def _nav(prefix: str, active: str) -> str:
    items = []
    for key, path, en, zh in NAV:
        current = ' aria-current="page"' if key == active else ""
        href = f"{prefix}{path}" if path else f"{prefix}index.html"
        items.append(f'<a class="nav-item" href="{href}"{current}>{both(en, zh)}</a>')
    return "".join(items)


def header(prefix: str, active: str) -> str:
    return (
        '<header class="mast">'
        '<div class="wrap mast-top">'
        f'<a class="mark" href="{prefix}index.html">'
        '<span class="mark-name">Yang Xiao</span>'
        f'<span class="mark-sub">{bt("Economics · Quantitative Research", "经济学 · 量化研究")}</span>'
        "</a>"
        '<div class="mast-tools">'
        '<button class="lang-toggle" type="button" data-lang-toggle aria-label="Switch language / 切换语言">'
        '<span class="both lt-en" lang="en">EN</span><span class="lt-sep" aria-hidden="true">/</span>'
        '<span class="both lt-zh" lang="zh-Hans">中文</span></button>'
        '<button class="menu-toggle" type="button" data-menu-toggle aria-expanded="false" aria-controls="site-nav">'
        f'{bt("Menu", "目录")}</button>'
        "</div></div>"
        f'<nav class="wrap mast-nav" id="site-nav" aria-label="Primary">{_nav(prefix, active)}</nav>'
        "</header>"
    )


def footer(prefix: str) -> str:
    links = (
        '<a href="https://github.com/YangXiaoShawn">GitHub</a>'
        '<a href="https://huggingface.co/ShawnChamberlain">Hugging Face</a>'
        f'<a href="{prefix}feed.xml">{bt("Update feed", "更新订阅")}</a>'
    )
    return (
        '<footer class="foot"><div class="wrap foot-grid">'
        '<p class="foot-motto"><em>Sapere aude.</em> '
        f'{bt("Dare to use your own reason.", "敢于运用你的理智。")}</p>'
        f'<nav class="foot-links" aria-label="Elsewhere">{links}</nav>'
        f'<p class="foot-copy">© {YEAR} Yang Xiao · {bt("All content is for research and teaching; nothing here is investment advice.", "本站内容仅用于研究与教学，不构成任何投资建议。")}</p>'
        "</div></footer>"
    )


def page(
    *,
    depth: int,
    active: str,
    title_en: str,
    title_zh: str,
    description: str,
    body: str,
    path: str,
    theme: str = "et",
    scripts: tuple[str, ...] = (),
    robots: str = "",
    prefix: str | None = None,
) -> str:
    """Return a complete HTML document.

    depth: number of directory levels below the site root (0 for /, 1 for /research/, 2 for /projects/x/).
    path: canonical path below the site root, e.g. "research/" or "" for the homepage.
    prefix: override for relative links (the 404 page uses "/" because it is served at any depth).
    """
    if prefix is None:
        prefix = "../" * depth
    full_title_en = f"{title_en} | Yang Xiao" if title_en != "Yang Xiao" else "Yang Xiao — Economics & Quantitative Research"
    full_title_zh = f"{title_zh} | Yang Xiao"
    fonts = FONTS_TROVE if theme == "trove" else FONTS_ET
    theme_css = f'<link rel="stylesheet" href="{prefix}assets/css/trove.css" />' if theme == "trove" else ""
    extra_js = "".join(f'<script src="{prefix}{src}" defer></script>' for src in scripts)
    robots_meta = f'<meta name="robots" content="{robots}" />' if robots else ""
    canonical = f"{SITE_URL}/{path}"
    return f"""<!doctype html>
<html lang="en" data-lang="en" data-title-zh="{esc(full_title_zh)}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
{LANG_BOOT}
<title>{esc(full_title_en)}</title>
<meta name="description" content="{esc(description)}" />
{robots_meta}<link rel="canonical" href="{canonical}" />
<meta property="og:type" content="website" />
<meta property="og:title" content="{esc(full_title_en)}" />
<meta property="og:description" content="{esc(description)}" />
<meta property="og:url" content="{canonical}" />
<meta property="og:image" content="{SITE_URL}/assets/og-visual-2026.png" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link rel="stylesheet" href="{fonts}" />
<link rel="stylesheet" href="{prefix}assets/css/site.css" />
{theme_css}<script src="{prefix}assets/js/site.js" defer></script>{extra_js}
</head>
<body class="theme-{theme}">
<a class="skip" href="#main">{bt("Skip to content", "跳到正文")}</a>
{header(prefix, active)}
<main id="main">
{body}
</main>
{footer(prefix)}
</body>
</html>
"""
