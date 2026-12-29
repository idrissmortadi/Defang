package com.defang.launcher.data.repository

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner

@RunWith(RobolectricTestRunner::class)
class QuranRepositoryTest {

    @Test
    fun `bundled corpus contains all 6236 verses with tafsir`() {
        val context: Context = ApplicationProvider.getApplicationContext()
        val lines = context.assets.open(QuranRepository.ASSET).bufferedReader().use { it.readLines() }

        val verses = QuranRepository.parse(lines)

        assertEquals(6236, verses.size)
        assertTrue(verses.all {
            it.key.isNotBlank() && it.surahName.isNotBlank() &&
                it.arabic.isNotBlank() && it.tafsir.isNotBlank()
        })
        val kursi = verses.single { it.key == "2:255" }
        assertEquals("البقرة", kursi.surahName)
    }

    @Test
    fun `parse skips malformed lines`() {
        val parsed = QuranRepository.parse(
            listOf("1:1\tالفاتحة\tبِسْمِ\tتفسير", "broken", "a\tb\tc\t\t")
        )

        assertEquals(1, parsed.size)
        assertEquals("1:1", parsed.single().key)
    }
}
