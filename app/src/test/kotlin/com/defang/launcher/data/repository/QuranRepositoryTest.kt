package com.defang.launcher.data.repository

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import com.defang.launcher.domain.model.QuranPassage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner

@RunWith(RobolectricTestRunner::class)
class QuranRepositoryTest {

    @Test
    fun `bundled corpus has Muyassar passages covering all 6236 ayat`() {
        val context: Context = ApplicationProvider.getApplicationContext()
        val lines = context.assets.open(QuranRepository.ASSET).bufferedReader().use { it.readLines() }

        val passages = QuranRepository.parse(lines)

        assertEquals(5278, passages.size)
        assertEquals(6236, passages.sumOf { it.ayat.size })
        assertTrue(passages.all {
            it.key.isNotBlank() && it.endKey.isNotBlank() && it.surahName.isNotBlank() &&
                it.tafsir.isNotBlank() && it.ayat.all { ayah -> ayah.isNotBlank() }
        })
        val grouped = passages.single { it.key == "101:6" }
        assertEquals("101:7", grouped.endKey)
        assertEquals(2, grouped.ayat.size)
        val kursi = passages.single { it.key == "2:255" }
        assertEquals("2:255", kursi.endKey)
        assertEquals("البقرة", kursi.surahName)
    }

    @Test
    fun `parse skips malformed lines`() {
        val parsed = QuranRepository.parse(
            listOf(
                "1:1\t1:1\tالفاتحة\tبِسْمِ\tتفسير",
                "broken",
                "a\tb\tc\td\t",
            )
        )

        assertEquals(1, parsed.size)
        assertEquals("1:1", parsed.first().key)
    }

    @Test
    fun `reading time scales with words and respects min and cap`() {
        val short = passageWithWords(20)
        assertEquals(10, short.readingSeconds(minSeconds = 10))

        val medium = passageWithWords(45)
        assertEquals(15, medium.readingSeconds(minSeconds = 10))

        val long = passageWithWords(400)
        assertEquals(60, long.readingSeconds(minSeconds = 10))

        val withHigherMin = passageWithWords(20)
        assertEquals(25, withHigherMin.readingSeconds(minSeconds = 25))
    }

    private fun passageWithWords(words: Int): QuranPassage =
        QuranPassage(
            key = "1:1",
            endKey = "1:1",
            surahName = "الفاتحة",
            ayat = List(words) { "كلمة" },
            tafsir = "",
        )
}
