package com.defang.launcher.domain.model

/** One ayah plus its simple tafsir, bundled offline for the personal Quran unlock. */
data class QuranVerse(
    /** Verse key, e.g. "2:255". */
    val key: String,
    /** Arabic surah name, e.g. "البقرة". */
    val surahName: String,
    val arabic: String,
    val tafsir: String,
)
