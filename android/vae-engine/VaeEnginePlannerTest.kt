package com.shonzy.mp3converter

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import java.io.ByteArrayInputStream
import java.io.File
import org.junit.Test

class VaeEnginePlannerTest {
    @Test fun sequentialInputStreamIsStagedCompletelyToCacheFile() {
        val bytes = ByteArray(180_123) { (it % 251).toByte() }
        val destination = File.createTempFile("vae-stage-test", ".bin")
        try {
            val copied = VaeEngine.stageSequentialInput(ByteArrayInputStream(bytes), destination, {}, { false })
            assertEquals(bytes.size.toLong(), copied)
            assertEquals(bytes.size.toLong(), destination.length())
            assertTrue(destination.readBytes().contentEquals(bytes))
        } finally {
            destination.delete()
        }
    }

    @Test fun cancelledSequentialStagingDeletesPartialCacheFile() {
        val bytes = ByteArray(180_123) { (it % 251).toByte() }
        val destination = File.createTempFile("vae-stage-cancel", ".bin")
        try {
            var pauseChecks = 0
            org.junit.Assert.assertThrows(InterruptedException::class.java) {
                VaeEngine.stageSequentialInput(
                    ByteArrayInputStream(bytes),
                    destination,
                    { pauseChecks++ },
                    { pauseChecks >= 2 }
                )
            }
            assertTrue(!destination.exists() || destination.length() == 0L)
        } finally {
            destination.delete()
        }
    }

    @Test fun emptySequentialInputIsRejectedAndCacheFileRemoved() {
        val destination = File.createTempFile("vae-stage-empty", ".bin")
        try {
            assertThrows(IllegalArgumentException::class.java) {
                VaeEngine.stageSequentialInput(ByteArrayInputStream(byteArrayOf()), destination, {}, { false })
            }
            assertTrue(!destination.exists() || destination.length() == 0L)
        } finally {
            destination.delete()
        }
    }

    @Test fun existingMp3WithoutClipUsesDirectCopy() {
        val result = VaeEnginePlanner.plan("audio/mpeg", 5_000_000L, 0L, null, 256, 8)
        assertEquals(VaeEnginePlanner.Mode.DIRECT_MP3_COPY, result.mode)
        assertEquals(5_000_000L, result.expectedDurationUs)
    }
    @Test fun mp3ClipRequiresDecodeAndReencode() {
        val result = VaeEnginePlanner.plan("audio/mpeg", 10_000_000L, 1_000_000L, 3_000_000L, 256, 8)
        assertEquals(VaeEnginePlanner.Mode.NATIVE_DECODE_LAME, result.mode)
        assertEquals(2_000_000L, result.expectedDurationUs)
    }
    @Test fun aacRequiresNativeDecodeAndLame() {
        val result = VaeEnginePlanner.plan("audio/mp4a-latm", 10_000_000L, 0L, null, 256, 8)
        assertEquals(VaeEnginePlanner.Mode.NATIVE_DECODE_LAME, result.mode)
    }
    @Test fun lowMemoryUsesSmallerBuffer() {
        val result = VaeEnginePlanner.plan("audio/mp4a-latm", 10_000_000L, 0L, null, 96, 8)
        assertEquals(32 * 1024, result.bufferBytes)
    }
    @Test fun lowCoreCountUsesSmallerBuffer() {
        val result = VaeEnginePlanner.plan("audio/mp4a-latm", 10_000_000L, 0L, null, 256, 2)
        assertEquals(32 * 1024, result.bufferBytes)
    }
    @Test fun normalDeviceUsesStandardBuffer() {
        val result = VaeEnginePlanner.plan("audio/mp4a-latm", 10_000_000L, 0L, null, 256, 8)
        assertEquals(64 * 1024, result.bufferBytes)
    }
    @Test fun invalidClipRangeIsRejected() {
        assertThrows(IllegalArgumentException::class.java) {
            VaeEnginePlanner.plan("audio/mp4a-latm", 10_000_000L, 3_000_000L, 2_000_000L, 256, 8)
        }
    }
}
