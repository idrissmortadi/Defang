package com.defang.launcher.domain.model

/** One Tafsir al-Muyassar passage: its ayah(s) plus the single tafsir covering them. */
data class QuranPassage(
    /** First ayah key, e.g. "2:255". */
    val key: String,
    /** Last ayah key; equal to [key] for single-ayah passages. */
    val endKey: String,
    /** Arabic surah name, e.g. "البقرة". */
    val surahName: String,
    val ayat: List<String>,
    val tafsir: String,
) {
    val wordCount: Int by lazy {
        ayat.sumOf(::countWords) + countWords(tafsir)
    }

    /**
     * Reading time scales with the text: at least [minSeconds], otherwise about
     * 3 words/second, capped at [MAX_READING_SECONDS]. Manual Open still lets the
     * reader take longer on the rare long passage.
     */
    fun readingSeconds(minSeconds: Int): Int {
        val paced = (wordCount + WORDS_PER_SECOND - 1) / WORDS_PER_SECOND
        return paced.coerceAtLeast(minSeconds).coerceAtMost(MAX_READING_SECONDS)
    }

    private fun countWords(text: String): Int =
        text.trim().split(WHITESPACE).count { it.isNotEmpty() }

    companion object {
        const val WORDS_PER_SECOND = 3
        const val MAX_READING_SECONDS = 60
        private val WHITESPACE = Regex("\\s+")
    }
}
