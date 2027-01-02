from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
gradle_file = root / "app/build.gradle.kts"
vae_file = root / "app/src/main/java/com/shonzy/mp3converter/VaeEngine.kt"
test_file = root / "app/src/test/java/com/shonzy/mp3converter/VaeEnginePlannerTest.kt"
for required in (main, gradle_file, vae_file, test_file):
    if not required.is_file():
        raise SystemExit(f"Required Android VAE input missing: {required}")

source = main.read_text(encoding="utf-8")
gradle = gradle_file.read_text(encoding="utf-8")

if 'testImplementation("junit:junit:4.13.2")' not in gradle:
    anchor = '    implementation("com.github.reubennguyen224:Lame-Wrapper-Android:9406e22a3fa7f19b6cd1af93030397287490bb13")'
    if gradle.count(anchor) != 1:
        raise SystemExit("Pinned LAME dependency anchor not found exactly once.")
    gradle = gradle.replace(anchor, anchor + '\n    testImplementation("junit:junit:4.13.2")', 1)
    gradle_file.write_text(gradle, encoding="utf-8")

convert_start = source.index("    private fun convert(uri: Uri) {")
worker_start = source.index("        worker.execute {", convert_start)
worker_end = source.index("\n    }\n\n    /**\n     * Decode the first audio track", worker_start)
new_worker = r'''        worker.execute {
            var stagedInput: File? = null
            var outputFile: File? = null
            val engine = VaeEngine(this@MainActivity)
            try {
                val metadata = queryVideoMetadata(uri)
                val sourceSizeLabel = metadata.second?.let { formatBytes(it) } ?: "unknown"
                logLine("Selected file metadata: name=${metadata.first}, size=$sourceSizeLabel")
                var probe = engine.probe(uri)
                if (probe == null) {
                    val availableBytes = StatFs(cacheDir.absolutePath).availableBytes
                    val expectedBytes = metadata.second
                    if (expectedBytes != null && expectedBytes > availableBytes) {
                        error("应用缓存空间不足，且文件提供方不支持直接读取。视频约 ${formatBytes(expectedBytes)}，可用空间 ${formatBytes(availableBytes)}。")
                    }
                    val staged = File.createTempFile("video_source_", ".bin", cacheDir)
                    stagedInput = staged
                    logLine("VAE source=cache-file; provider did not expose a seekable URI")
                    android.util.Log.d("MP4toMP3", "VAE source=cache-file")
                    copyUriToCache(uri, staged, expectedBytes)
                    probe = engine.probe(staged)
                } else {
                    logLine("VAE source=content-uri; no full input copy required")
                    android.util.Log.d("MP4toMP3", "VAE source=content-uri")
                }
                val activeProbe = probe ?: error("无法读取视频音轨信息。")
                val plan = engine.plan(activeProbe, clipSelection.startUs, clipSelection.endUs)
                logLine("VAE plan=${plan.decision.mode}; mime=${activeProbe.mime}; durationUs=${activeProbe.durationUs}; memoryClass=${activeProbe.memoryClassMb}MB; cpuCores=${activeProbe.cpuCores}; ioBuffer=${plan.decision.bufferBytes}; reason=${plan.decision.reason}")
                android.util.Log.d("MP4toMP3", "VAE plan=${plan.decision.mode}; mime=${activeProbe.mime}; buffer=${plan.decision.bufferBytes}")

                val base = (metadata.first ?: "audio")
                    .substringAfterLast('/')
                    .substringBeforeLast('.')
                    .replace(Regex("[^\\p{L}\\p{N}_ -]"), "_")
                    .take(48)
                    .ifBlank { "audio" }
                suggestedName = "$base.mp3"
                outputFile = File(cacheDir, "converted_${System.currentTimeMillis()}.mp3")
                if (cancelRequested) throw InterruptedException("用户取消转换")

                runOnUiThread {
                    pauseButton.isEnabled = true
                    pauseButton.text = tr("pause")
                    progress.isIndeterminate = false
                    progress.max = 1000
                    progress.progress = 0
                    progressText.text = "0%"
                }
                updateStatus(
                    if (plan.decision.mode == VaeEnginePlanner.Mode.DIRECT_MP3_COPY) "正在直接提取 MP3 音轨…" else "正在解码音轨并编码 MP3…",
                    0
                )
                val target = outputFile ?: error("无法创建临时 MP3 文件。")
                engine.execute(
                    plan,
                    target,
                    waitIfPaused = { waitIfPaused() },
                    isCancelled = { cancelRequested },
                    onProgress = { fraction ->
                        val safeFraction = fraction.coerceIn(0f, 1f)
                        runOnUiThread {
                            if (!isFinishing && !isDestroyed) {
                                progress.progress = (safeFraction * 1000f).toInt()
                                progressText.text = "${(safeFraction * 100f).toInt()}%"
                            }
                        }
                    }
                ) { inputSource, output, bufferBytes, onProgress ->
                    decodeAndEncodeMp3(inputSource, output, clipSelection, bufferBytes, onProgress)
                }

                if (cancelRequested) throw InterruptedException("用户取消转换")
                val validation = engine.validate(target, plan.decision.expectedDurationUs)
                logLine("VAE validation passed; outputBytes=${validation.bytes}; durationUs=${validation.durationUs}")
                android.util.Log.d("MP4toMP3", "VAE validation passed")
                stagedInput?.delete()
                stagedInput = null
                convertedFile = target
                logLine("Native conversion completed; outputBytes=${target.length()}")
                runOnUiThread {
                    finishBusyState()
                    status.text = "转换成功，正在保存到下载目录…"
                    saveConvertedToDownloads(target)
                }
            } catch (e: Throwable) {
                stagedInput?.delete()
                outputFile?.let { engine.recover(it) }
                logException("VAE Engine conversion failed", e)
                runOnUiThread {
                    finishBusyState()
                    status.text = if (e is InterruptedException || cancelRequested) {
                        "已取消转换。"
                    } else {
                        "处理失败：${e.localizedMessage ?: e.javaClass.simpleName}。可导出诊断日志。"
                    }
                }
            } finally {
                stagedInput?.delete()
            }
        }'''
source = source[:worker_start] + new_worker + source[worker_end:]

helper = r'''

    private fun copyUriToCache(uri: Uri, destination: File, expectedBytes: Long?) {
        updateStatus("正在读取视频…", null)
        var copied = 0L
        val buffer = ByteArray(64 * 1024)
        contentResolver.openInputStream(uri)?.use { rawInput ->
            BufferedInputStream(rawInput, buffer.size).use { input ->
                BufferedOutputStream(FileOutputStream(destination), buffer.size).use { output ->
                    while (true) {
                        waitIfPaused()
                        if (cancelRequested) throw InterruptedException("用户取消转换")
                        val count = input.read(buffer)
                        if (count < 0) break
                        output.write(buffer, 0, count)
                        copied += count
                        if (copied % (4L * 1024 * 1024) < buffer.size) {
                            val message = if (expectedBytes != null && expectedBytes > 0L) {
                                "正在读取视频… ${formatBytes(copied)} / ${formatBytes(expectedBytes)}"
                            } else {
                                "正在读取视频… ${formatBytes(copied)}"
                            }
                            updateStatus(message, null)
                        }
                    }
                    output.flush()
                }
            }
        } ?: error("无法打开所选视频。请重新选择文件并授予访问权限。")
        require(copied > 0L) { "所选文件为空，未读取到视频数据。" }
        logLine("Fallback source staging completed; bytes=$copied")
    }
'''
comment_anchor = "    /**\n     * Decode the first audio track"
if source.count(comment_anchor) != 1:
    raise SystemExit("Decoder documentation anchor not found exactly once.")
source = source.replace(comment_anchor, helper + "\n" + comment_anchor, 1)

old_signature = "private fun decodeAndEncodeMp3(input: File, output: File, clipSelection: ClipSelection, onProgress: (Float) -> Unit)"
new_signature = "private fun decodeAndEncodeMp3(source: VaeEngine.Source, output: File, clipSelection: ClipSelection, bufferBytes: Int, onProgress: (Float) -> Unit)"
if source.count(old_signature) != 1:
    raise SystemExit("Original decoder signature not found exactly once.")
source = source.replace(old_signature, new_signature, 1)
source = source.replace(
    "            extractor.setDataSource(input.absolutePath)",
    "            when (source) {\n                is VaeEngine.Source.ContentUri -> extractor.setDataSource(this@MainActivity, source.uri, null)\n                is VaeEngine.Source.CachedFile -> extractor.setDataSource(source.file.absolutePath)\n            }",
    1
)
source = source.replace(
    "            val mp3Output = BufferedOutputStream(FileOutputStream(output), 64 * 1024)",
    "            val mp3Output = BufferedOutputStream(FileOutputStream(output), bufferBytes)",
    1
)
source = source.replace(
    "            val mp3Buffer = ByteArray(64 * 1024)",
    "            val mp3Buffer = ByteArray(bufferBytes)",
    1
)
for token in ("VaeEngine(this@MainActivity)", "VAE source=content-uri", "engine.validate(target, plan.decision.expectedDurationUs)"):
    if token not in source:
        raise SystemExit(f"VAE integration verification failed: {token}")
main.write_text(source, encoding="utf-8")
print("Applied Android VAE Engine integration: direct URI streaming, MP3 stream-copy, adaptive buffers, validation and recovery.")
