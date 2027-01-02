package com.shonzy.mp3converter

import android.app.ActivityManager
import android.content.Context
import android.media.MediaExtractor
import android.media.MediaFormat
import android.net.Uri
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import android.os.ParcelFileDescriptor
import java.io.BufferedOutputStream
import java.io.File
import java.io.FileOutputStream
import java.nio.ByteBuffer
import kotlin.math.abs

internal object VaeEnginePlanner {
    enum class Mode { DIRECT_MP3_COPY, NATIVE_DECODE_LAME }
    data class Decision(val mode: Mode, val expectedDurationUs: Long?, val bufferBytes: Int, val reason: String)

    fun plan(mime: String, durationUs: Long, clipStartUs: Long, clipEndUs: Long?, memoryClassMb: Int, cpuCores: Int): Decision {
        require(clipStartUs >= 0L) { "开始时间不能小于零。" }
        require(clipEndUs == null || clipEndUs > clipStartUs) { "结束时间必须晚于开始时间。" }
        val knownDuration = durationUs.takeIf { it > 0L }
        if (knownDuration != null) {
            require(clipStartUs < knownDuration) { "开始时间超出媒体时长。" }
            if (clipEndUs != null) require(clipEndUs <= knownDuration + 50_000L) { "结束时间超出媒体时长。" }
        }
        val effectiveEnd = clipEndUs ?: knownDuration
        val expected = effectiveEnd?.minus(clipStartUs)?.takeIf { it > 0L }
        val direct = mime.equals("audio/mpeg", true) && clipStartUs == 0L && clipEndUs == null
        val smallBuffer = memoryClassMb in 1..128 || cpuCores <= 2
        return Decision(
            if (direct) Mode.DIRECT_MP3_COPY else Mode.NATIVE_DECODE_LAME,
            expected,
            if (smallBuffer) 32 * 1024 else 64 * 1024,
            when {
                direct -> "existing MP3 with no clip range"
                clipStartUs > 0L || clipEndUs != null -> "clip range requires decode and re-encode"
                else -> "input codec requires native decode and LAME encode"
            }
        )
    }
}

internal class VaeEngine(private val context: Context) {
    sealed class Source {
        data class ContentUri(val uri: Uri) : Source()
        data class CachedFile(val file: File) : Source()
    }
    data class Probe(
        val source: Source,
        val audioTrackIndex: Int,
        val mime: String,
        val durationUs: Long,
        val memoryClassMb: Int,
        val cpuCores: Int
    )
    data class Plan(val probe: Probe, val decision: VaeEnginePlanner.Decision)
    data class Validation(val bytes: Long, val durationUs: Long)

    /** Null means this provider cannot supply a seekable URI; caller should stage to cache. */
    fun probe(uri: Uri): Probe? {
        if (!isSeekable(uri)) return null
        val extractor = MediaExtractor()
        try {
            try { extractor.setDataSource(context, uri, null) } catch (_: Exception) { return null }
            return buildProbe(extractor, Source.ContentUri(uri))
        } finally { extractor.release() }
    }

    fun probe(file: File): Probe {
        val extractor = MediaExtractor()
        try {
            extractor.setDataSource(file.absolutePath)
            return buildProbe(extractor, Source.CachedFile(file))
        } finally { extractor.release() }
    }

    private fun isSeekable(uri: Uri): Boolean {
        var pfd: ParcelFileDescriptor? = null
        return try {
            pfd = context.contentResolver.openFileDescriptor(uri, "r") ?: return false
            Os.lseek(pfd.fileDescriptor, 0L, OsConstants.SEEK_CUR)
            true
        } catch (_: Exception) {
            false
        } finally {
            try { pfd?.close() } catch (_: Exception) {}
        }
    }

    private fun buildProbe(extractor: MediaExtractor, source: Source): Probe {
        var audioIndex = -1
        var audioFormat: MediaFormat? = null
        for (index in 0 until extractor.trackCount) {
            val format = extractor.getTrackFormat(index)
            val mime = format.getString(MediaFormat.KEY_MIME) ?: continue
            if (mime.startsWith("audio/")) { audioIndex = index; audioFormat = format; break }
        }
        val format = audioFormat ?: error("视频中没有找到可解码的音轨。")
        val mime = format.getString(MediaFormat.KEY_MIME) ?: error("无法识别音轨编码。")
        val durationUs = if (format.containsKey(MediaFormat.KEY_DURATION)) format.getLong(MediaFormat.KEY_DURATION) else -1L
        val manager = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        return Probe(source, audioIndex, mime, durationUs, manager.memoryClass, Runtime.getRuntime().availableProcessors().coerceAtLeast(1))
    }

    companion object {
        fun stageSequentialInput(
            input: java.io.InputStream,
            destination: File,
            waitIfPaused: () -> Unit,
            isCancelled: () -> Boolean,
            onBytesCopied: (Long) -> Unit = {}
        ): Long {
            var copied = 0L
            val buffer = ByteArray(64 * 1024)
            try {
                java.io.BufferedInputStream(input, buffer.size).use { source ->
                    BufferedOutputStream(FileOutputStream(destination), buffer.size).use { output ->
                        while (true) {
                            waitIfPaused()
                            if (isCancelled()) throw InterruptedException("用户取消转换")
                            val count = source.read(buffer)
                            if (count < 0) break
                            output.write(buffer, 0, count)
                            copied += count
                            onBytesCopied(copied)
                        }
                        output.flush()
                    }
                }
                require(copied > 0L) { "所选文件为空，未读取到视频数据。" }
                return copied
            } catch (error: Throwable) {
                // Never leave a truncated cache file that could be mistaken for a staged input.
                destination.delete()
                throw error
            }
        }
    }

    fun plan(probe: Probe, startUs: Long, endUs: Long?): Plan = Plan(
        probe,
        VaeEnginePlanner.plan(probe.mime, probe.durationUs, startUs, endUs, probe.memoryClassMb, probe.cpuCores)
    )

    fun execute(
        plan: Plan,
        output: File,
        waitIfPaused: () -> Unit,
        isCancelled: () -> Boolean,
        onProgress: (Float) -> Unit,
        decodeAndEncode: (Source, File, Int, (Float) -> Unit) -> Unit
    ) {
        when (plan.decision.mode) {
            VaeEnginePlanner.Mode.DIRECT_MP3_COPY -> copyMp3(plan, output, waitIfPaused, isCancelled, onProgress)
            VaeEnginePlanner.Mode.NATIVE_DECODE_LAME -> decodeAndEncode(plan.probe.source, output, plan.decision.bufferBytes, onProgress)
        }
    }

    private fun copyMp3(plan: Plan, output: File, waitIfPaused: () -> Unit, isCancelled: () -> Boolean, onProgress: (Float) -> Unit) {
        val extractor = MediaExtractor()
        var copied = 0L
        try {
            when (val source = plan.probe.source) {
                is Source.ContentUri -> extractor.setDataSource(context, source.uri, null)
                is Source.CachedFile -> extractor.setDataSource(source.file.absolutePath)
            }
            extractor.selectTrack(plan.probe.audioTrackIndex)
            val buffer = ByteBuffer.allocateDirect(256 * 1024)
            val bytes = ByteArray(buffer.capacity())
            BufferedOutputStream(FileOutputStream(output), plan.decision.bufferBytes).use { stream ->
                var lastProgress = 0L
                while (true) {
                    waitIfPaused()
                    if (isCancelled()) throw InterruptedException("用户取消转换")
                    buffer.clear()
                    val size = extractor.readSampleData(buffer, 0)
                    if (size < 0) break
                    require(size <= bytes.size) { "MP3 音频帧超过安全缓冲区大小。" }
                    buffer.position(0)
                    buffer.get(bytes, 0, size)
                    stream.write(bytes, 0, size)
                    copied += size
                    val timeUs = extractor.sampleTime
                    if (plan.probe.durationUs > 0L && timeUs >= 0L && SystemClock.elapsedRealtime() - lastProgress >= 200L) {
                        onProgress((timeUs.toFloat() / plan.probe.durationUs).coerceIn(0f, 0.99f))
                        lastProgress = SystemClock.elapsedRealtime()
                    }
                    if (!extractor.advance()) break
                }
                stream.flush()
            }
            require(copied > 128L) { "没有读取到有效 MP3 音频帧。" }
            onProgress(1f)
        } finally { extractor.release() }
    }

    fun validate(output: File, expectedDurationUs: Long?): Validation {
        require(output.isFile && output.length() > 128L) { "编码器未生成有效 MP3 文件。" }
        val extractor = MediaExtractor()
        try {
            extractor.setDataSource(output.absolutePath)
            var durationUs = 0L
            var foundMp3 = false
            for (index in 0 until extractor.trackCount) {
                val format = extractor.getTrackFormat(index)
                if (format.getString(MediaFormat.KEY_MIME)?.equals("audio/mpeg", true) == true) {
                    foundMp3 = true
                    if (format.containsKey(MediaFormat.KEY_DURATION)) durationUs = format.getLong(MediaFormat.KEY_DURATION).coerceAtLeast(0L)
                    break
                }
            }
            require(foundMp3) { "输出文件未包含可识别的 MP3 音轨。" }
            if (expectedDurationUs != null && durationUs > 0L) {
                require(abs(durationUs - expectedDurationUs) <= 2_000_000L) { "输出时长与预期不符。" }
            }
            return Validation(output.length(), durationUs)
        } finally { extractor.release() }
    }

    fun recover(output: File) { if (output.exists()) output.delete() }
}
