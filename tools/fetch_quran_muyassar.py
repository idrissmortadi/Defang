#!/usr/bin/env python3
"""Regenerate app/src/main/assets/quran_muyassar.tsv (personal Quran unlock feature).

Sources (fetched once at dev time; the app itself never touches the network):
- Arabic Quran text (Uthmani): Quran.com API v4 /quran/verses/uthmani
- Tafsir: التفسير الميسر (Tafsir Muyassar, resource id 16) via Quran.com API v4

Output format: one verse per line, tab-separated:
  verse_key \t surah_name_ar \t arabic_verse \t tafsir_text
HTML tags and entities in the tafsir are stripped, whitespace normalized.
"""
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

API = "https://api.quran.com/api/v4"
TAFSIR_ID = 16
OUT = Path(__file__).resolve().parent.parent / "app/src/main/assets/quran_muyassar.tsv"


def get(path, **params):
    r = requests.get(f"{API}{path}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_chapter(n: int):
    verses = get("/quran/verses/uthmani", chapter_number=n)["verses"]
    # by_chapter paginates (10/page by default) and omits verses whose tafsir is
    # grouped under an earlier verse in the same passage; missing ones are filled
    # in from /by_ayah below.
    tafsirs = get(f"/tafsirs/{TAFSIR_ID}/by_chapter/{n}", per_page=300)["tafsirs"]
    tmap = {t["verse_key"]: clean(t["text"]) for t in tafsirs}
    return [(v["verse_key"], clean(v["text_uthmani"]), tmap.get(v["verse_key"], "")) for v in verses]


def fetch_tafsir_by_ayah(key: str):
    return key, clean(get(f"/tafsirs/{TAFSIR_ID}/by_ayah/{key}")["tafsir"].get("text", ""))


def main():
    chapters = get("/chapters", language="ar")["chapters"]
    names = {c["id"]: c["name_arabic"] for c in chapters}
    by_chapter = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for n, rows in enumerate(ex.map(fetch_chapter, range(1, 115)), start=1):
            by_chapter[n] = rows

    missing = [key for rows in by_chapter.values() for key, _, tafsir in rows if not tafsir]
    print(f"missing after by_chapter: {len(missing)}", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=8) as ex:
        fixed = dict(ex.map(fetch_tafsir_by_ayah, missing))

    out = []
    for n in range(1, 115):
        surah = names[n]
        for key, verse, tafsir in by_chapter[n]:
            tafsir = tafsir or fixed.get(key, "")
            if not tafsir:
                raise SystemExit(f"missing tafsir for {key}")
            out.append((key, surah, verse, tafsir))

    out.sort(key=lambda r: tuple(int(x) for x in r[0].split(":")))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for fields in out:
            assert all("\t" not in x and "\n" not in x and "\r" not in x for x in fields)
            f.write("\t".join(fields) + "\n")
    print(f"wrote {len(out)} verses to {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
