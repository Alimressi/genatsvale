#!/usr/bin/env python3
"""
Сборка сайта Genatsvale.

Тексты лежат в content.json, витрина блюд — в menu.json, разметка —
в template.html. Чтобы что-то поменять: правите JSON и запускаете

    python3 build.py

Скрипт заново создаёт index.html (азербайджанский), ru/index.html,
en/index.html, а также sitemap.xml и robots.txt.
Готовые index.html руками не редактируйте: их перезапишет следующая сборка.

Полное меню на сайте намеренно не дублируется: оно живёт в кассовой системе
ресторана (menuUrl в menu.json), там цены всегда актуальные. На сайте —
четыре блюда с фотографиями и кнопка в это меню.
"""

import html
import json
import os
import re
from datetime import date

# Адрес сайта. После подключения своего домена поменять на https://genatsvale.az
SITE = "https://alimressi.github.io/genatsvale"

LANGS = {
    "az": {"dir": "",    "label": "AZ", "locale": "az_AZ", "menu": "az"},
    "ru": {"dir": "ru/", "label": "RU", "locale": "ru_RU", "menu": "ru"},
    "en": {"dir": "en/", "label": "EN", "locale": "en_US", "menu": "en"},
}
DEFAULT = "az"


def url_for(lang):
    return SITE + "/" + LANGS[lang]["dir"]


def hreflang_block():
    rows = [
        f'<link rel="alternate" hreflang="{lg}" href="{url_for(lg)}">'
        for lg in LANGS
    ]
    rows.append(f'<link rel="alternate" hreflang="x-default" href="{url_for(DEFAULT)}">')
    return "\n".join(rows)


def switcher(current):
    """Переключатель языков: настоящие ссылки, чтобы их видел поисковик."""
    out = []
    for lg, meta in LANGS.items():
        # с любой страницы поднимаемся в корень, оттуда в нужный язык
        up = "" if LANGS[current]["dir"] == "" else "../"
        href = (up + meta["dir"]) or "./"
        cur = ' aria-current="page"' if lg == current else ""
        out.append(
            f'        <a class="langs__btn" href="{href}" hreflang="{lg}"{cur}>{meta["label"]}</a>'
        )
    return "\n".join(out)


def price_text(value, lang):
    """1.7 -> «1,7 ₼», 14 -> «14 ₼». В английском дробная часть через точку."""
    if float(value) == int(value):
        num = str(int(value))
    else:
        num = f"{float(value):g}"
        if lang != "en":
            num = num.replace(".", ",")
    return f"{num} ₼"


def peek_block(menu, lang, asset_prefix):
    """Витрина: несколько блюд с фотографией, названием, составом и ценой."""
    e = html.escape
    cards = []
    for item in menu["items"]:
        t = item[lang]
        desc = f'\n            <p class="dish__desc">{e(t["d"])}</p>' if t.get("d") else ""
        cards.append(
            f"""        <article class="dish reveal">
          <figure class="dish__shot shot" data-ph="images/{item['img']}.jpg">
            <img src="{asset_prefix}images/{item['img']}.jpg" alt="{e(t['n'])}"
                 loading="lazy" decoding="async" width="700" height="700">
          </figure>
          <div class="dish__body">
            <h3 class="dish__name">{e(t['n'])}</h3>{desc}
          </div>
          <p class="dish__price">{price_text(item['price'], lang)}</p>
        </article>"""
        )
    return '      <div class="dishes">\n' + "\n".join(cards) + "\n      </div>"


def build():
    tpl = open("template.html", encoding="utf-8").read()
    content = json.load(open("content.json", encoding="utf-8"))
    menu = json.load(open("menu.json", encoding="utf-8"))

    for lang, meta in LANGS.items():
        d = content[lang]
        prefix = "" if meta["dir"] == "" else "../"
        # у меню ресторана свои языковые версии
        menu_url = f'{menu["menuUrl"]}/{meta["menu"]}/2/products'

        page = tpl
        page = page.replace("{{LANG}}", lang)
        page = page.replace("{{SITE}}", SITE)
        page = page.replace("{{A}}", prefix)
        page = page.replace("{{CANONICAL}}", url_for(lang))
        page = page.replace("{{OGLOCALE}}", meta["locale"])
        page = page.replace("{{HREFLANG}}", hreflang_block())
        page = page.replace("{{LANGSW}}", switcher(lang))
        page = page.replace("{{MENUURL}}", menu_url)
        page = page.replace("{{PEEK}}", peek_block(menu, lang, prefix))
        for key, val in d.items():
            page = page.replace("{{" + key + "}}", val)

        left = re.findall(r"\{\{[a-zA-Z0-9._]+\}\}", page)
        if left:
            raise SystemExit(f"[{lang}] не заменено: {sorted(set(left))}")

        out_dir = meta["dir"].rstrip("/")
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "index.html")
        open(path, "w", encoding="utf-8").write(page)
        print(f"  {path:20} {len(page)//1024} КБ")

    print(f"  блюд на витрине: {len(menu['items'])}")

    today = date.today().isoformat()
    urls = []
    for lang in LANGS:
        alts = "\n".join(
            f'      <xhtml:link rel="alternate" hreflang="{lg}" href="{url_for(lg)}"/>'
            for lg in LANGS
        )
        urls.append(
            f"""  <url>
    <loc>{url_for(lang)}</loc>
{alts}
    <lastmod>{today}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>{'1.0' if lang == DEFAULT else '0.9'}</priority>
  </url>"""
        )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    open("sitemap.xml", "w", encoding="utf-8").write(sitemap)
    print("  sitemap.xml")

    open("robots.txt", "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"
    )
    print("  robots.txt")


if __name__ == "__main__":
    print("Сборка:")
    build()
    print("Готово.")
