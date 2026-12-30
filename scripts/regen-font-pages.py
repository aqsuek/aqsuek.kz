#!/usr/bin/env python3
"""Regenerate Qarip font detail pages + sitemap from fonts.json."""
from __future__ import annotations

import json
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote_plus

import aq_chrome as chrome

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site" / "qarip"
DATA = SITE / "data" / "fonts.json"
FONT_DIR = SITE / "font"
SITEMAP = SITE / "sitemap-fonts.xml"
ASSET_V = "qarip1"  # legacy
V = {"css": "qarip10", "site": "qarip5", "lib": "qarip7", "detail": "qarip3", "lg": "lg33"}
OG_IMAGE = "https://aqsuek.kz/qarip/assets/og-create.jpg"
ARCHIVE_CDN = "https://raw.githubusercontent.com/aqsuek/aqsuek.kz/tanba-fonts-v1/site/tanba/downloads/"
# Fonts that won't open or lack Kazakh letters (checked 2 Nov 2026). They get no page,
# no sitemap entry and no "similar" links; keep in step with HIDDEN in site/aq/glass.js.
HIDDEN = {"dela-gothic-one", "st-africa", "spectrashell", "black-rose", "telingaterdisplay",
          "manrope", "playfair-display", "orelega-one", "ponomar"}

PREVIEW = "Қазақ тілі — ғажап тіл. Ә, Ғ, Қ, Ң, Ө, Ұ, Ү, Һ, І"
GLYPHS = "Әә · Ғғ · Ққ · Ңң · Өө · Ұұ · Үү · Һһ · Іі"
DISCLAIMER = (
    "Qarip қаріптердің қазақ әліпбиін қолдауын тексеруге және оларды табуды жеңілдетуге арналған. "
    "Қаріптердің авторлық құқықтары тиісті құқық иелеріне тиесілі. "
    "Коммерциялық қолданар алдында әр қаріптің лицензия шарттарын тексеріңіз."
)

LICENSE = {
    "open": (
        "Open Source",
        "Бұл қаріп open source (көбіне SIL OFL). Коммерциялық қолданар алдында лицензия шарттарын тексеріңіз.",
    ),
    "commercial": (
        "Commercial use",
        "Коммерциялық қолдануға рұқсат етілген болуы мүмкін. Шарттарды тексеріңіз.",
    ),
    "personal": (
        "Personal use",
        "Негізінен жеке қолдануға арналған. Коммерциялық қолданар алдында шарттарды тексеріңіз.",
    ),
    "own": (
        "AQSUEK қаріпі",
        "Бұл — AQSUEK-тің өз қаріпі. Тегін жүктеп, орнатып қолдана аласыз.",
    ),
    "check": (
        "Лицензияны тексеріңіз",
        "Лицензия туралы толық ақпарат расталмаған. Коммерциялық қолданбас бұрын құқық иесінің шарттарын тексеріңіз.",
    ),
}


STYLE_USE = {
    "Дисплей": [
        ("Қайда жарасады", "Дисплей қаріптер ірі көлемде жақсы көрінеді: постер, баннер, Instagram Stories тақырыбы, YouTube мұқабасы, логотип не афиша. Мінезі айқын болғандықтан ұзақ мәтінге емес, бір-екі сөздік тақырыпқа қолданған дұрыс."),
        ("Қайда жарасады", "Бұл — назар аударту үшін жасалған дисплей қаріп. Оны тақырыпқа, жарнама слоганына, Stories мұқабасына не іс-шара афишасына қойыңыз, ал негізгі мәтінге қарапайым санс-сериф таңдаңыз."),
    ],
    "Санс-сериф": [
        ("Қайда жарасады", "Санс-сериф (тырнақшасыз) қаріптер экранда таза оқылады. Сайт, қосымша интерфейсі, презентация, Stories мәтіні мен субтитрге ыңғайлы. Тақырыпқа да, негізгі мәтінге де қолдануға болады."),
        ("Қайда жарасады", "Тырнақшасыз қаріп болғандықтан ол заманауи әрі ұқыпты көрінеді: презентация, мәзір, инфографика, әлеуметтік желі посты және сайт мәтіні үшін жақсы таңдау."),
    ],
    "Сериф": [
        ("Қайда жарасады", "Сериф (тырнақшалы) қаріптер ұзақ мәтінді оқуды жеңілдетеді және салмақты көрінеді: кітап, журнал, мақала, шақыру қағазы, сертификат не ресми құжат үшін лайық."),
        ("Қайда жарасады", "Тырнақшалы қаріп мәтінге классикалық, сенімді рең береді. Оны баспа материалына, мақала тақырыбына, мейрамхана мәзіріне не шақыруға қолданып көріңіз."),
    ],
    "Қолжазба": [
        ("Қайда жарасады", "Қолжазба қаріптер қолмен жазылғандай жылы әсер береді: құттықтау, той шақыруы, ашықхат, Stories-тағы жеке жазба не брендтің қолтаңбасы үшін лайық. Кіші көлемде оқылуы қиындауы мүмкін, сондықтан ірі жазыңыз."),
        ("Қайда жарасады", "Бұл қаріп жазудың табиғи қозғалысын береді. Құттықтау, шақыру, кафе мәзіріндегі тақырып не Stories-тағы қысқа сөз үшін жақсы, ал ұзақ мәтінге қарапайым қаріппен жұптаған дұрыс."),
    ],
    "Моно": [
        ("Қайда жарасады", "Моноширинді қаріпте әр әріптің ені бірдей. Ол код жазуға, кесте, техникалық құжат, терминал стиліндегі дизайн мен минималистік постерге ыңғайлы."),
        ("Қайда жарасады", "Әріптері тең енді болғандықтан бұл қаріп бағандарды түзу ұстайды: бағдарлама коды, сандар кестесі, «техно» стиліндегі Stories не постер үшін жарайды."),
    ],
}


def about_html(font: dict, names: dict[str, str], is_google: bool) -> str:
    name = escape(font["name"])
    style = font.get("style") or "Дисплей"
    variants = STYLE_USE.get(style, STYLE_USE["Дисплей"])
    head, use = variants[sum(map(ord, font["slug"])) % len(variants)]
    maker = (font.get("maker") or "").strip()
    author = (font.get("author") or "").strip()
    parts = []
    origin = []
    if is_google:
        origin.append(f"{name} — ашық лицензиялы қаріп, оны сайтқа тікелей қосуға не компьютерге орнатуға болады.")
    elif author:
        origin.append(f"{name} қаріпінің авторы — {escape(author)}.")
    elif maker and "Жеке жинақ" not in maker:
        origin.append(f"{name} қаріпін жасаған — {escape(maker)}.")
    origin.append(f"Санаты: {escape(style)} ({escape(font.get('category') or '')}).")
    if font.get("about"):
        origin.append(escape(font["about"]))
    parts.append(f"<p>{' '.join(origin)}</p>")
    parts.append(f"<h3>{head}</h3><p>{use}</p>")
    parts.append(
        "<h3>Қазақ әріптерін тексеру</h3>"
        f"<p>Жоғарыдағы терезеде {name} қаріпінің Ә, Ғ, Қ, Ң, Ө, Ұ, Ү, Һ, І әріптерін көрсететінін өз мәтініңізбен тексере аласыз. "
        "Егер қай да бір әріп басқа қаріппен ауысып көрінсе, ол таңба бұл қаріпте жоқ деген сөз — қолданар алдында міндетті түрде қараңыз.</p>"
    )
    sim = [names.get(s, s) for s in (font.get("similar") or [])][:3]
    if sim:
        links = ", ".join(f'<a href="/qarip/font/{escape(s)}/">{escape(names.get(s, s))}</a>' for s in (font.get("similar") or [])[:3])
        parts.append(f"<h3>Ұқсас нұсқалар</h3><p>Стилі жақын қаріптер: {links}. Бірнешеуін салыстырып, мәтініңізге ең жарасатынын таңдаңыз.</p>")
    install = (
        f'<p>Қаріпті жүктеп, архивтен шығарыңыз да, .ttf не .otf файлын ашып «Орнату» батырмасын басыңыз. Толық нұсқаулық: '
        f'<a href="/blog/qazaqsha-qarip-ornatu/">қазақша қаріпті компьютер мен телефонға орнату</a>. '
        f'Орнатпай-ақ {name} қаріпімен Stories жасағыңыз келсе — <a href="/tanba/stories/">Таңба редакторын</a> ашыңыз.</p>'
    )
    parts.append("<h3>Қалай орнатамын</h3>" + install)
    return (
        '<section class="font-detail-about" aria-labelledby="about-title">'
        f'<h2 id="about-title">{name} туралы</h2>' + "".join(parts) + "</section>"
    )


def own_styles(font: dict) -> tuple[str, str]:
    """(<style> for the head, styles section) for the site's own fonts: every cut as live text."""
    if font.get("license") != "own" or not font.get("faces"):
        return "", ""
    fam = f"{font['name']} Styles"
    css = "".join(
        f"@font-face{{font-family:'{fam}';font-weight:{f['weight']};font-style:{f['style']};font-display:swap;src:url('{f['url']}') format('woff2')}}"
        for f in font["faces"]
    )
    css += (
        f".own-tag{{justify-self:start;font-size:13px;font-weight:600;padding:5px 11px;border-radius:999px;background:var(--tint-glass);color:var(--on-tint)}}"
        ".own-cuts{padding:clamp(18px,3vw,28px);margin-bottom:18px;display:grid;gap:14px}.own-cuts h2{font-size:22px}"
        ".own-cuts p{margin:0;display:grid;gap:2px;min-width:0}.own-cuts small{font-size:13px;color:var(--muted)}"
        f".own-cuts b{{font:400 clamp(28px,5vw,46px)/1.25 '{fam}',sans-serif;overflow-wrap:anywhere}}"
    )
    rows = "".join(
        f'<p><small>{escape(f["label"])}</small><b style="font-weight:{f["weight"]};font-style:{f["style"]}">Қазақстан, Бали 2027</b></p>'
        for f in font["faces"]
    )
    return (
        f"<style>{css}</style>\n",
        f'\n    <section class="own-cuts glass" aria-labelledby="cuts-title"><h2 id="cuts-title">{len(font["faces"])} стиль</h2>{rows}</section>\n',
    )


def google_css(family: str) -> str:
    q = quote_plus(family)
    return f"https://fonts.googleapis.com/css2?family={q}:ital,wght@0,400;0,700;1,400&display=swap"


def detail_html(font: dict, names: dict[str, str]) -> str:
    font = {**font, "similar": [x for x in (font.get("similar") or []) if x in names]}
    name = font["name"]
    slug = font["slug"]
    style = font.get("style") or "Қаріп"
    category = font.get("category") or ""
    license_key = font.get("license") or "check"
    badge, license_copy = LICENSE.get(license_key, LICENSE["check"])
    author = (font.get("author") or "").strip()
    is_google = font.get("source") == "google" or str(font.get("preview") or "").startswith("google:")
    family = font["family"]
    preview = font.get("preview") or ""
    download = font.get("download") or ""
    # Archives aren't on GitHub Pages; link straight to the tag CDN (same rule as qarip-lib.js).
    if download.startswith(("/qarip/downloads/", "/tanba/downloads/")):
        download = ARCHIVE_CDN + download.rsplit("/", 1)[-1]
    author_block = (
        f'<p class="font-detail-author">Автор: {escape(author)}</p>'
        if author
        else ""
    )
    similar_links = "".join(
        f'<a class="font-similar-card" href="/qarip/font/{escape(s)}/"><strong>{escape(names.get(s, s))}</strong></a>'
        for s in font.get("similar") or []
    )
    similar = (
        f'<section class="font-detail-similar" aria-labelledby="similar-title">'
        f'<h2 id="similar-title">Ұқсас қаріптер</h2>'
        f'<div class="similar-grid">{similar_links}</div></section>'
        if similar_links
        else ""
    )

    url = f"https://aqsuek.kz/qarip/font/{slug}/"
    og_image = f"https://aqsuek.kz/qarip/og/{slug}.jpg" if (ROOT / "site" / "qarip" / "og" / f"{slug}.jpg").exists() else OG_IMAGE
    title = f"{name} — қазақша қаріп, жүктеу және тексеру"
    if len(title) > 58:
        title = f"{name} — қазақша қаріп жүктеу"
    if len(title) > 58:
        title = f"{name} қаріпі"
    origin = "Ашық лицензия. " if is_google else ""
    description = (
        f"{name} қазақша қаріпін онлайн тексеріп, қазақ әріптерін (Ә Ғ Қ Ң Ө Ұ Ү Һ І) қарап "
        f"және жүктеп алыңыз. {origin}Санат: {style}. Qarip каталогы."
    )
    style_line = f"{style} · {category}" if category else style
    google_link = (
        f'<link rel="stylesheet" href="{escape(google_css(family))}"/>\n'
        if is_google
        else ""
    )
    if is_google:
        dl_btn = (
            f'<a class="font-download" href="{escape(download)}" target="_blank" rel="noreferrer">'
            f"Жүктеу</a>"
        )
    else:
        dl_btn = f'<a class="font-download" href="{escape(download)}" download>Жүктеу</a>'

    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Qarip", "item": "https://aqsuek.kz/qarip/"},
                    {"@type": "ListItem", "position": 2, "name": "Қаріптер", "item": "https://aqsuek.kz/qarip/#catalog"},
                    {"@type": "ListItem", "position": 3, "name": name, "item": url},
                ],
            },
            {
                "@type": "WebPage",
                "@id": url,
                "url": url,
                "name": title,
                "description": description,
                "inLanguage": "kk",
                "isPartOf": {"@type": "WebSite", "name": "Qarip", "url": "https://aqsuek.kz/qarip/"},
                "about": {
                    "@type": "CreativeWork",
                    "name": name,
                    "genre": style,
                    "inLanguage": "kk",
                },
            },
        ],
    }
    own_css, own_cuts = own_styles(font)
    own_tag = '<span class="own-tag">Жаңа · өз қаріпіміз</span>\n      ' if font.get("isNew") and own_css else ""
    disclaimer = "Қаріптің авторлық құқығы AQSUEK-ке тиесілі." if own_css else DISCLAIMER
    ld = json.dumps(json_ld, ensure_ascii=False, separators=(",", ":"))
    source_attr = "google" if is_google else "local"

    google_family = quote_plus(family).replace("+", "+")
    return f"""<!DOCTYPE html>
<html lang="kk">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"/>
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}"/>
<meta name="robots" content="index,follow,max-image-preview:large"/>
<link rel="canonical" href="{escape(url)}"/>
<link rel="icon" href="/qarip/favicon.svg" type="image/svg+xml"/>
<meta property="og:type" content="website"/>
<meta property="og:locale" content="kk_KZ"/>
<meta property="og:site_name" content="Qarip"/>
<meta property="og:title" content="{escape(title)}"/>
<meta property="og:description" content="{escape(description)}"/>
<meta property="og:url" content="{escape(url)}"/>
<meta property="og:image" content="{og_image}"/>
<meta property="og:image:width" content="1200"/>
<meta property="og:image:height" content="630"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{escape(title)}"/>
<meta name="twitter:description" content="{escape(description)}"/>
<meta name="twitter:image" content="{og_image}"/>
{chrome.head_assets()}{google_link}{own_css}<script type="application/ld+json">{ld}</script>
</head>
<body>
{chrome.backdrop("ӘҒҚ")}{chrome.header("kk", "qarip")}
<main id="main" class="font-detail" data-slug="{escape(slug)}" data-name="{escape(name)}" data-family="{escape(family)}" data-preview="{escape(preview)}" data-download="{escape(download)}" data-license="{escape(license_key)}" data-style="{escape(style)}" data-source="{source_attr}">
  <div class="wrap">
    <nav class="crumbs" aria-label="Жол"><a href="/qarip/">Qarip</a><span aria-hidden="true">/</span><span>{escape(style)}</span></nav>
    <header class="fd-head">
      {own_tag}<h1>{escape(name)}</h1>
      {author_block}
      <p class="lead">{escape(name)} қаріпін өз мәтініңізбен тексеріп, қазақ әріптерін қарап, жүктеп алыңыз.</p>
    </header>

    <div class="fd-grid">
      <section class="fd-stage glass" aria-label="Қаріп үлгісі">
        <label class="tester-label">Өз мәтініңізді жазыңыз
          <input class="detail-preview-input" value="{escape(PREVIEW)}" aria-label="Қаріпті тексеру мәтіні"/>
        </label>
        <div class="size-control"><span>Өлшем</span><input class="detail-size" type="range" min="20" max="72" value="40" aria-label="Мәтін өлшемі"/><strong>40px</strong></div>
        <p class="font-detail-preview" style="font-family:'{escape(family)}', sans-serif">{escape(PREVIEW)}</p>
        <p class="font-detail-letters" style="font-family:'{escape(family)}', sans-serif">{GLYPHS}</p>
        <p class="glyph-live">Қазақ әліпбиі: тексерілуде</p>
      </section>

      <section class="fd-panel glass strong" aria-label="Жүктеу және лицензия">
        <div class="font-detail-meta">
          <span>{escape(style_line)}</span>
          <span class="license-badge" data-license="{escape(license_key)}">{escape(badge)}</span>
        </div>
        <p class="license-copy">{escape(license_copy)}</p>
        <div class="font-detail-actions">
          {dl_btn}
          <button type="button" class="font-favorite" aria-pressed="false" aria-label="Ұнағандарға қосу"></button>
          <a class="font-detail-stories" href="/tanba/stories/?font={quote_plus(slug)}">Story-де қолдану</a>
        </div>
        <p class="disclaimer">{escape(disclaimer)}</p>
      </section>
    </div>
{own_cuts}
    <div class="prose glass">{about_html(font, names, is_google).replace('<section class="font-detail-about" aria-labelledby="about-title">', '').replace('</section>', '')}</div>

    {similar.replace('class="font-detail-similar"', 'class="block font-detail-similar"').replace('<h2 id="similar-title">', '<div class="head"><h2 id="similar-title">').replace('</h2><div class="similar-grid">', '</h2></div><div class="similar-grid">')}
  </div>
</main>
{chrome.footer("kk")}{chrome.tabbar("kk", "qarip")}<script src="/qarip/qarip-lib.js?v={V["lib"]}"></script>
<script src="/qarip/font-detail.js?v={V["detail"]}"></script>
{chrome.scripts()}</body>
</html>
"""


def write_sitemap(fonts: list[dict]) -> None:
    today = date.today().isoformat()
    urls = [("https://aqsuek.kz/qarip/", "1.0")] + [
        (f"https://aqsuek.kz/qarip/font/{f['slug']}/", "0.6") for f in fonts
    ]
    body = "\n".join(
        (
            f"  <url><loc>{escape(u)}</loc>"
            f"<lastmod>{today}</lastmod>"
            f"<changefreq>weekly</changefreq>"
            f"<priority>{p}</priority></url>"
        )
        for u, p in urls
    )
    SITEMAP.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</urlset>\n",
        encoding="utf-8",
    )
    print(f"wrote sitemap {len(urls)} urls → {SITEMAP.relative_to(ROOT)}")
    write_root_sitemaps(today)


def write_root_sitemaps(today: str | None = None) -> None:
    today = today or date.today().isoformat()
    site = ROOT / "site"
    pages = [
        ("https://aqsuek.kz/", "1.0", "daily"),
        ("https://aqsuek.kz/qarip/", "0.9", "daily"),
        ("https://aqsuek.kz/tanba/", "0.8", "weekly"),
        ("https://aqsuek.kz/tanba/stories/", "0.8", "weekly"),
    ]
    pages_body = "\n".join(
        (
            f"  <url><loc>{escape(u)}</loc>"
            f"<lastmod>{today}</lastmod>"
            f"<changefreq>{freq}</changefreq>"
            f"<priority>{p}</priority></url>"
        )
        for u, p, freq in pages
    )
    if False: (site / "sitemap-pages.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{pages_body}\n"
        "</urlset>\n",
        encoding="utf-8",
    )
    (site / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <sitemap><loc>https://aqsuek.kz/sitemap-pages.xml</loc><lastmod>{today}</lastmod></sitemap>\n"
        f"  <sitemap><loc>https://aqsuek.kz/qarip/sitemap-fonts.xml</loc><lastmod>{today}</lastmod></sitemap>\n"
        "</sitemapindex>\n",
        encoding="utf-8",
    )
    (site / "tanba" / "sitemap-fonts.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <sitemap><loc>https://aqsuek.kz/qarip/sitemap-fonts.xml</loc><lastmod>{today}</lastmod></sitemap>\n"
        "</sitemapindex>\n",
        encoding="utf-8",
    )


def main() -> None:
    fonts = [f for f in json.loads(DATA.read_text(encoding="utf-8")) if f["slug"] not in HIDDEN]
    names = {f["slug"]: f["name"] for f in fonts}
    keep = {f["slug"] for f in fonts}
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    for path in FONT_DIR.glob("*/index.html"):
        if path.parent.name not in keep:
            path.unlink()
            try:
                path.parent.rmdir()
            except OSError:
                pass
    for font in fonts:
        path = FONT_DIR / font["slug"] / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(detail_html(font, names), encoding="utf-8")
    write_sitemap(fonts)
    print(f"wrote {len(fonts)} font pages")


if __name__ == "__main__":
    main()
