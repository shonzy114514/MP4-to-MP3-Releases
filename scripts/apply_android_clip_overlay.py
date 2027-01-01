from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
if not main.is_file():
    raise SystemExit(f"Android MainActivity.kt not found: {main}")
source = main.read_text(encoding="utf-8")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return text.replace(old, new, 1)

source = replace_once(source, "import android.widget.Button\n", "import android.widget.Button\nimport android.widget.EditText\n", "EditText import")
source = replace_once(source, "import java.util.concurrent.atomic.AtomicLong\n", "import java.util.concurrent.atomic.AtomicLong\nimport kotlin.math.ceil\n", "ceil import")
source = replace_once(source, """    private lateinit var formatsLabel: TextView
    private lateinit var resultHeadingLabel: TextView""", """    private lateinit var formatsLabel: TextView
    private lateinit var clipStartLabel: TextView
    private lateinit var clipEndLabel: TextView
    private lateinit var clipHintLabel: TextView
    private lateinit var clipStartInput: EditText
    private lateinit var clipEndInput: EditText
    private lateinit var resultHeadingLabel: TextView
    private lateinit var tutorialHeadingLabel: TextView
    private lateinit var tutorialBodyLabel: TextView""", "clip UI fields")
source = replace_once(source, """    private var currentLanguage = "zh-CN"

    private lateinit var status: TextView""", """    private var currentLanguage = "zh-CN"
    private data class ClipSelection(val startUs: Long, val endUs: Long?)

    private lateinit var status: TextView""", "clip selection model")

source = replace_once(source, """        pickButton = Button(this).apply {
            text = "选择 MP4 并转换""" , """        clipStartLabel = TextView(this).apply {
            text = "开始时间"
            textSize = 12f
            setTextColor(Color.rgb(91, 107, 132))
        }
        clipEndLabel = TextView(this).apply {
            text = "结束时间"
            textSize = 12f
            setTextColor(Color.rgb(91, 107, 132))
        }
        val clipPreferences = getSharedPreferences("settings", MODE_PRIVATE)
        clipStartInput = EditText(this).apply {
            setText(clipPreferences.getString("clipStart", "00:00:00"))
            hint = "00:00:00"
            textSize = 14f
            isSingleLine = true
            inputType = android.text.InputType.TYPE_CLASS_TEXT
            setPadding(dp(12), dp(7), dp(12), dp(7))
            background = roundedSurface(Color.WHITE, 10, 0xFFE3E9F2.toInt(), 1)
        }
        clipEndInput = EditText(this).apply {
            setText(clipPreferences.getString("clipEnd", ""))
            hint = "00:00:00"
            textSize = 14f
            isSingleLine = true
            inputType = android.text.InputType.TYPE_CLASS_TEXT
            setPadding(dp(12), dp(7), dp(12), dp(7))
            background = roundedSurface(Color.WHITE, 10, 0xFFE3E9F2.toInt(), 1)
        }
        val clipControls = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            val startColumn = LinearLayout(this@MainActivity).apply {
                orientation = LinearLayout.VERTICAL
                addView(clipStartLabel, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(4) })
                addView(clipStartInput, LinearLayout.LayoutParams(-1, dp(44)))
            }
            val endColumn = LinearLayout(this@MainActivity).apply {
                orientation = LinearLayout.VERTICAL
                addView(clipEndLabel, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(4) })
                addView(clipEndInput, LinearLayout.LayoutParams(-1, dp(44)))
            }
            addView(startColumn, LinearLayout.LayoutParams(0, -2, 1f).apply { rightMargin = dp(7) })
            addView(endColumn, LinearLayout.LayoutParams(0, -2, 1f).apply { leftMargin = dp(7) })
        }
        clipHintLabel = TextView(this).apply {
            text = "格式 HH:MM:SS；结束时间留空表示提取到结尾。"
            textSize = 11f
            setTextColor(Color.rgb(120, 133, 153))
            setPadding(dp(2), dp(5), dp(2), dp(10))
        }

        pickButton = Button(this).apply {
            text = "选择 MP4 并转换""" , "clip controls UI")
source = replace_once(source, """        content.addView(formatsLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(pickButton, LinearLayout.LayoutParams(-1, dp(58)))""", """        content.addView(formatsLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(clipControls, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(3) })
        content.addView(clipHintLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(pickButton, LinearLayout.LayoutParams(-1, dp(58)))""", "clip controls layout")

source = replace_once(source, """    private fun convert(uri: Uri) {
        if (!isConverting.compareAndSet(false, true)) return""", """    private fun convert(uri: Uri) {
        val clipSelection = try {
            parseClipSelection()
        } catch (e: IllegalArgumentException) {
            status.text = e.message ?: "剪辑时间无效。"
            return
        }
        android.util.Log.d("MP4toMP3", "Clip selection parsed; startUs=${clipSelection.startUs}; endUs=${clipSelection.endUs ?: \"end\"}")
        getSharedPreferences("settings", MODE_PRIVATE).edit()
            .putString("clipStart", clipStartInput.text.toString().trim())
            .putString("clipEnd", clipEndInput.text.toString().trim())
            .apply()
        if (!isConverting.compareAndSet(false, true)) return""", "parse and persist clip range")
source = replace_once(source, "decodeAndEncodeMp3(sourceForDecode, targetForEncode) { fraction ->", "decodeAndEncodeMp3(sourceForDecode, targetForEncode, clipSelection) { fraction ->", "pass clip selection")
source = replace_once(source, "private fun decodeAndEncodeMp3(input: File, output: File, onProgress: (Float) -> Unit) {", "private fun decodeAndEncodeMp3(input: File, output: File, clipSelection: ClipSelection, onProgress: (Float) -> Unit) {", "decoder signature")

source = replace_once(source, """            val durationUs = if (audioFormat.containsKey(MediaFormat.KEY_DURATION))
                audioFormat.getLong(MediaFormat.KEY_DURATION).coerceAtLeast(1L) else -1L

            decoder = MediaCodec.createDecoderByType(mime)""", """            val durationUs = if (audioFormat.containsKey(MediaFormat.KEY_DURATION))
                audioFormat.getLong(MediaFormat.KEY_DURATION).coerceAtLeast(1L) else -1L
            if (durationUs > 0L && clipSelection.startUs >= durationUs) {
                error("开始时间超出媒体时长。")
            }
            val clipEndUs = clipSelection.endUs ?: durationUs.takeIf { it > 0L }
            if (clipEndUs != null) {
                require(clipEndUs > clipSelection.startUs) { "结束时间必须晚于开始时间。" }
                if (durationUs > 0L) require(clipEndUs <= durationUs + 50_000L) { "结束时间超出媒体时长。" }
            }
            val segmentDurationUs = clipEndUs?.minus(clipSelection.startUs) ?: -1L
            if (clipSelection.startUs > 0L) {
                extractor.seekTo(clipSelection.startUs, MediaExtractor.SEEK_TO_PREVIOUS_SYNC)
            }

            decoder = MediaCodec.createDecoderByType(mime)""", "duration validation and seek")
source = replace_once(source, """                        val sampleSize = extractor.readSampleData(inputBuffer, 0)
                        if (sampleSize < 0) {""", """                        val sampleSize = extractor.readSampleData(inputBuffer, 0)
                        val sampleTime = extractor.sampleTime
                        if (sampleSize < 0 || (clipEndUs != null && sampleTime >= clipEndUs)) {""", "stop input at clip end")
source = replace_once(source, """                            val sampleTime = extractor.sampleTime.coerceAtLeast(0L)
                            decoder.queueInputBuffer(inputIndex, 0, sampleSize, sampleTime, 0)""", """                            val safeSampleTime = sampleTime.coerceAtLeast(0L)
                            decoder.queueInputBuffer(inputIndex, 0, sampleSize, safeSampleTime, 0)""", "avoid duplicate sampleTime declaration")

old_pcm = """                            val usableSamples = pcm.size - (pcm.size % pcmChannels)
                            if (usableSamples > 0) {
                                val bytesEncoded = lame!!.encodeBufferInterLeaved(
                                    if (usableSamples == pcm.size) pcm else pcm.copyOf(usableSamples),
                                    usableSamples / pcmChannels,
                                    mp3Buffer
                                )
                                if (bytesEncoded > 0) mp3Output.write(mp3Buffer, 0, bytesEncoded)
                            }
                            if (durationUs > 0 && info.presentationTimeUs >= 0) {
                                val now = android.os.SystemClock.elapsedRealtime()
                                if (now - lastProgressUpdate >= 200L) {
                                    onProgress((info.presentationTimeUs.toFloat() / durationUs).coerceIn(0f, 0.99f))
                                    lastProgressUpdate = now
                                }
                            }"""
new_pcm = """                            val usableSamples = pcm.size - (pcm.size % pcmChannels)
                            val frameCount = usableSamples / pcmChannels
                            val chunkStartUs = info.presentationTimeUs.coerceAtLeast(0L)
                            if (encodedPcmFrames == 0L || info.presentationTimeUs % 500_000L < 25_000L) {
                                android.util.Log.d("MP4toMP3", "Decoder PCM chunk; ptsUs=$chunkStartUs; frames=$frameCount; clipStartUs=${clipSelection.startUs}; clipEndUs=${clipEndUs ?: \"end\"}")
                            }
                            val firstFrame = if (chunkStartUs < clipSelection.startUs) {
                                ceil((clipSelection.startUs - chunkStartUs).toDouble() * pcmSampleRate / 1_000_000.0).toInt().coerceIn(0, frameCount)
                            } else 0
                            val lastFrame = if (clipEndUs != null) {
                                ceil((clipEndUs - chunkStartUs).toDouble() * pcmSampleRate / 1_000_000.0).toInt().coerceIn(0, frameCount)
                            } else frameCount
                            if (lastFrame > firstFrame) {
                                val fromSample = firstFrame * pcmChannels
                                val toSample = lastFrame * pcmChannels
                                val selectedPcm = if (fromSample == 0 && toSample == pcm.size) pcm
                                    else pcm.copyOfRange(fromSample, toSample)
                                encodedPcmFrames += (selectedPcm.size / pcmChannels).toLong()
                                val bytesEncoded = lame!!.encodeBufferInterLeaved(
                                    selectedPcm,
                                    selectedPcm.size / pcmChannels,
                                    mp3Buffer
                                )
                                if (bytesEncoded > 0) mp3Output.write(mp3Buffer, 0, bytesEncoded)
                            }
                            if (segmentDurationUs > 0L && info.presentationTimeUs >= 0) {
                                val now = android.os.SystemClock.elapsedRealtime()
                                if (now - lastProgressUpdate >= 200L) {
                                    val relativeUs = (info.presentationTimeUs - clipSelection.startUs).coerceAtLeast(0L)
                                    onProgress((relativeUs.toFloat() / segmentDurationUs).coerceIn(0f, 0.99f))
                                    lastProgressUpdate = now
                                }
                            }"""
source = replace_once(source, old_pcm, new_pcm, "trim PCM frames and segment progress")
source = replace_once(source, """            val mp3Buffer = ByteArray(64 * 1024)

            while (!outputDone) {""", """            val mp3Buffer = ByteArray(64 * 1024)
            var encodedPcmFrames = 0L

            while (!outputDone) {""", "count encoded PCM frames")
source = replace_once(source, """            val encoder = lame ?: error("未能初始化 MP3 编码器。")
            val flushed = encoder.flush(mp3Buffer)""", """            android.util.Log.d("MP4toMP3", "Clip PCM frames encoded=$encodedPcmFrames; expectedUs=${segmentDurationUs}")
            require(encodedPcmFrames > 0L) { "所选时间范围内没有可编码的音频数据。" }
            val encoder = lame ?: error("未能初始化 MP3 编码器。")
            val flushed = encoder.flush(mp3Buffer)""", "reject empty clip output")
source = replace_once(source, """                        outputDone = (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0
                        decoder.releaseOutputBuffer(outputIndex, false)""", """                        val reachedClipEnd = clipEndUs != null && info.presentationTimeUs >= clipEndUs
                        outputDone = reachedClipEnd || (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0
                        decoder.releaseOutputBuffer(outputIndex, false)""", "stop decoder at clip end")

parser = """    private fun parseClipSelection(): ClipSelection {
        fun parseTime(raw: String, defaultValue: Long?): Long? {
            val value = raw.trim()
            if (value.isEmpty()) return defaultValue
            val parts = value.split(":")
            require(parts.size == 3) { "时间格式应为 HH:MM:SS。" }
            val hours = parts[0].toLongOrNull()
            val minutes = parts[1].toLongOrNull()
            val seconds = parts[2].toLongOrNull()
            require(hours != null && minutes != null && seconds != null && hours in 0L..999L && minutes in 0L..59L && seconds in 0L..59L) {
                "时间格式应为 HH:MM:SS，分钟和秒需在 00–59 之间。"
            }
            return hours * 3600L + minutes * 60L + seconds
        }
        val startSeconds = parseTime(clipStartInput.text.toString(), 0L) ?: 0L
        val endSeconds = parseTime(clipEndInput.text.toString(), null)
        require(endSeconds == null || endSeconds > startSeconds) { "结束时间必须晚于开始时间。" }
        return ClipSelection(startSeconds * 1_000_000L, endSeconds?.times(1_000_000L))
    }

"""
source = replace_once(source, "private fun decodeAndEncodeMp3(input: File, output: File, clipSelection: ClipSelection, onProgress: (Float) -> Unit) {", parser + "private fun decodeAndEncodeMp3(input: File, output: File, clipSelection: ClipSelection, onProgress: (Float) -> Unit) {", "insert clip parser")

anchor = """                "formats" to listOf("支持 MP4、3GP、MKV、WebM、TS 等；具体取决于设备解码能力。", "支援 MP4、3GP、MKV、WebM、TS 等；實際支援取決於裝置解碼能力。", "MP4, 3GP, MKV, WebM and TS; support depends on your device decoders.", "MP4、3GP、MKV、WebM、TS などに対応。端末のデコーダーに依存します。", "MP4, 3GP, MKV, WebM, TS 등을 지원하며 기기 디코더에 따라 달라집니다.", "MP4, 3GP, MKV, WebM et TS ; selon les décodeurs de l’appareil.", "MP4, 3GP, MKV, WebM und TS; abhängig von den Geräte-Decodern.", "MP4, 3GP, MKV, WebM y TS; depende de los decodificadores del dispositivo.", "MP4, 3GP, MKV, WebM и TS; зависит от декодеров устройства.", "MP4, 3GP, MKV, WebM e TS; depende dos descodificadores do dispositivo."),"""
replacement = anchor + """
                "clipStart" to listOf("开始时间", "開始時間", "Clip start", "開始時刻", "시작 시간", "Début", "Start", "Inicio", "Начало", "Início"),
                "clipEnd" to listOf("结束时间", "結束時間", "Clip end", "終了時刻", "종료 시간", "Fin", "Ende", "Fin", "Конец", "Fim"),
                "clipHint" to listOf("格式 HH:MM:SS；结束时间留空表示提取到结尾。", "格式 HH:MM:SS；結束時間留空表示提取至結尾。", "Use HH:MM:SS; leave end time blank to extract to the end.", "HH:MM:SS形式。終了時刻を空欄にすると最後まで抽出します。", "HH:MM:SS 형식이며 종료 시간을 비우면 끝까지 추출합니다.", "Format HH:MM:SS ; laissez la fin vide pour extraire jusqu’au bout.", "Format HH:MM:SS; Endzeit leer lassen, um bis zum Ende zu extrahieren.", "Formato HH:MM:SS; deja el final vacío para extraer hasta el final.", "Формат ЧЧ:ММ:СС; оставьте конец пустым для извлечения до конца.", "Formato HH:MM:SS; deixe o fim vazio para extrair até o final."),
                "tutorial" to listOf("使用教程", "使用教學", "How to use", "使い方", "사용 방법", "Guide d’utilisation", "Anleitung", "Cómo usar", "Как использовать", "Como usar"),
                "tutorialBody" to listOf(
                    "1. 选择一个受支持的视频文件。\\n2. 按需设置开始和结束时间。\\n3. 点击“选择视频并提取音频”。\\n4. 完成后，在上方“转换结果”区域预览音频或查看文件位置。",
                    "1. 選擇支援的影片檔案。\\n2. 可按需要設定開始與結束時間。\\n3. 點選「選擇影片並提取音訊」。\\n4. 完成後，在上方「轉換結果」區域預覽音訊或查看檔案位置。",
                    "1. Select a supported video file.\\n2. Set start and end times if needed.\\n3. Tap “Select video and extract audio”.\\n4. When finished, preview the audio or view its location in the Conversion result section above.",
                    "1. 対応している動画ファイルを選択します。\\n2. 必要に応じて開始・終了時刻を設定します。\\n3. 「動画を選択して音声を抽出」をタップします。\\n4. 完了後、上の「変換結果」で音声を再生するか保存場所を確認します。",
                    "1. 지원되는 동영상 파일을 선택합니다.\\n2. 필요하면 시작 및 종료 시간을 설정합니다.\\n3. “동영상 선택 및 오디오 추출”을 누릅니다.\\n4. 완료되면 위의 변환 결과에서 오디오를 미리 듣거나 파일 위치를 확인합니다.",
                    "1. Sélectionnez un fichier vidéo pris en charge.\\n2. Définissez les heures de début et de fin si nécessaire.\\n3. Touchez « Choisir une vidéo et extraire l’audio ».\\n4. Une fois terminé, préécoutez l’audio ou consultez son emplacement dans la section Résultat ci-dessus.",
                    "1. Wählen Sie eine unterstützte Videodatei aus.\\n2. Legen Sie bei Bedarf Start- und Endzeit fest.\\n3. Tippen Sie auf „Video auswählen und Audio extrahieren“.\\n4. Spielen Sie anschließend im Bereich „Ergebnis“ oben die Audiodatei ab oder öffnen Sie ihren Speicherort.",
                    "1. Selecciona un archivo de vídeo compatible.\\n2. Ajusta el inicio y el final si lo necesitas.\\n3. Pulsa «Seleccionar vídeo y extraer audio».\\n4. Al terminar, previsualiza el audio o consulta su ubicación en la sección Resultado de arriba.",
                    "1. Выберите поддерживаемый видеофайл.\\n2. При необходимости задайте начало и конец.\\n3. Нажмите «Выбрать видео и извлечь аудио».\\n4. После завершения прослушайте аудио или откройте его расположение в разделе «Результат» выше.",
                    "1. Selecione um ficheiro de vídeo compatível.\\n2. Defina o início e o fim, se necessário.\\n3. Toque em “Selecionar vídeo e extrair áudio”.\\n4. No fim, pré-visualize o áudio ou consulte a localização na secção Resultado acima."
                ),"""
source = replace_once(source, anchor, replacement, "clip translations")
source = replace_once(source, """        formatsLabel.text = text("formats")
        clipStartLabel.text = text("clipStart")
        clipEndLabel.text = text("clipEnd")
        clipHintLabel.text = text("clipHint")
        resultHeadingLabel.text = text("result")""", """        formatsLabel.text = text("formats")
        clipStartLabel.text = text("clipStart")
        clipEndLabel.text = text("clipEnd")
        clipHintLabel.text = text("clipHint")
        resultHeadingLabel.text = text("result")
        tutorialHeadingLabel.text = text("tutorial")
        tutorialBodyLabel.text = text("tutorialBody")
        previewButton.text = text("preview")""", "apply clip translations")

source = replace_once(source, """            text = "选择一个 MP4 文件，开始提取音频。"
""", """            text = "等待选择视频文件。"
""", "generic result status")
source = replace_once(source, """            text = "转换完成后，文件名称和保存位置会显示在这里。"
""", """            text = "暂无转换结果。"
""", "result placeholder")
source = replace_once(source, """        content.addView(resultCard, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(30) })

        footerLabel = TextView(this).apply {""", """        content.addView(resultCard, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(30) })

        val tutorialCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = roundedSurface(Color.WHITE, 20, 0xFFE8EDF5.toInt(), 1)
            elevation = dp(2).toFloat()
            setPadding(dp(20), dp(18), dp(20), dp(18))
        }
        tutorialHeadingLabel = TextView(this).apply {
            text = "使用教程"
            textSize = 16f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(39, 55, 81))
            setPadding(0, 0, 0, dp(10))
        }
        tutorialBodyLabel = TextView(this).apply {
            text = "1. 选择一个受支持的视频文件。\\\\n2. 按需设置开始和结束时间。\\\\n3. 点击“选择视频并提取音频”。\\\\n4. 完成后，在上方“转换结果”区域预览音频或查看文件位置。"
            textSize = 13f
            setTextColor(Color.rgb(91, 107, 132))
            setLineSpacing(dp(5).toFloat(), 1f)
        }
        tutorialCard.addView(tutorialHeadingLabel, LinearLayout.LayoutParams(-1, -2))
        tutorialCard.addView(tutorialBodyLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(tutorialCard, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(16) })

        footerLabel = TextView(this).apply {""", "insert independent tutorial card")

main.write_text(source, encoding="utf-8")
print("Applied Android clip-range overlay.")
