#!/usr/bin/env python3
"""Regenerate app/src/main/assets/quran_muyassar.tsv (personal Quran unlock feature).

Sources (fetched once at dev time; the app itself never touches the network):
- Arabic Quran text (Uthmani): Quran.com API v4 /quran/verses/uthmani
- Tafsir: التفسير الميسر (Tafsir Muyassar, resource id 16) via Quran.com API v4

The unit is a Tafsir al-Muyassar passage: the one or more consecutive ayat that
share a single tafsir entry. The API's by_chapter listing returns one entry per
passage, keyed by its first ayah; a passage runs until the verse before the next
passage's first ayah (or the end of the surah). This keeps ayat and their tafsir
together instead of showing an isolated fragment.

Output format: one passage per line, tab-separated:
  start_key \t end_key \t surah_name_ar \t ayat_joined_by_U+001F \t tafsir_text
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
AYAH_SEP = "\u001f"


def get(path, **params):
    r = requests.get(f"{API}{path}", params=params, timeout=60)
    r.raise_for_status()
    return r.json()


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def ayah_key(number: int, ayah: int) -> str:
    return f"{number}:{ayah}"


def fetch_chapter(number: int):
    verses = get("/quran/verses/uthmani", chapter_number=number)["verses"]
    verses_by_ayah = {}
    for v in verses:
        _, ayah = v["verse_key"].split(":")
        verses_by_ayah[int(ayah)] = clean(v["text_uthmani"])
    last_ayah = max(verses_by_ayah)

    # Paginated 10/page by default; one chapter has up to 286 ayat.
    entries = get(f"/tafsirs/{TAFSIR_ID}/by_chapter/{number}", per_page=300)["tafsirs"]
    entries.sort(key=lambda e: int(e["verse_key"].split(":")[1]))
    starts = [int(e["verse_key"].split(":")[1]) for e in entries]

    passages = []
    for i, entry in enumerate(entries):
        start = starts[i]
        end = starts[i + 1] - 1 if i + 1 < len(entries) else last_ayah
        ayat = [verses_by_ayah[a] for a in range(start, end + 1)]
        tafsir = clean(entry["text"])
        if not tafsir:
            raise SystemExit(f"missing tafsir for {number}:{start}")
        passages.append((number, start, end, ayat, tafsir))

    covered = sum(len(p[3]) for p in passages)
    if covered != len(verses):
        raise SystemExit(f"chapter {number}: passages cover {covered}/{len(verses)} ayat")
    return passages


def main():
    chapters = get("/chapters", language="ar")["chapters"]
    names = {c["id"]: c["name_arabic"] for c in chapters}
    all_passages = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for number, passages in enumerate(ex.map(fetch_chapter, range(1, 115)), start=1):
            surah = names[number]
            for num, start, end, ayat, tafsir in passages:
                all_passages.append((
                    ayah_key(num, start), ayah_key(num, end), surah, AYAH_SEP.join(ayat), tafsir
                ))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for start, end, surah, ayat, tafsir in all_passages:
            for ayah in ayat.split(AYAH_SEP):
                assert all(
                    "\t" not in x and "\n" not in x and "\r" not in x
                    for x in (start, end, surah, ayah, tafsir)
                )
            f.write("\t".join((start, end, surah, ayat, tafsir)) + "\n")
    total_ayat = sum(len(p[3].split(AYAH_SEP)) for p in all_passages)
    print(f"wrote {len(all_passages)} passages covering {total_ayat} ayat to {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
