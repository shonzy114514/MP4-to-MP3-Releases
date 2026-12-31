#!/usr/bin/env python3
from pathlib import Path
import sys
if len(sys.argv) != 2: raise SystemExit("usage: apply_151_patch.py <project-root>")
root=Path(sys.argv[1])
main=root/"app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
s=main.read_text(encoding="utf-8")
def rep(old,new,label):
    global s
    n=s.count(old)
    if n != 1: raise SystemExit(f"{label}: expected one match, found {n}")
    s=s.replace(old,new,1)
rep("    private lateinit var drawer: DrawerLayout\n","    private lateinit var drawer: DrawerLayout\n    private lateinit var homeScroll: ScrollView\n    private var showingHistory = false\n","history page state")
rep("    private lateinit var subtitleLabel: TextView\n","    private lateinit var subtitleLabel: TextView\n    private lateinit var formatsLabel: TextView\n","format label field")
rep("""        pickButton = Button(this).apply {
""","""        formatsLabel = TextView(this).apply {
            text = "支持 MP4、3GP、MKV、WebM、TS 等常见格式；实际支持取决于设备解码能力。"
            textSize = 12f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(120, 133, 153))
            setPadding(dp(8), 0, dp(8), dp(18))
        }

        pickButton = Button(this).apply {
""","format label creation")
rep("""        content.addView(subtitleLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(pickButton, LinearLayout.LayoutParams(-1, dp(58)))
""","""        content.addView(subtitleLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(formatsLabel, LinearLayout.LayoutParams(-1, -2))
        content.addView(pickButton, LinearLayout.LayoutParams(-1, dp(58)))
""","format label placement")
rep("""        drawer.addView(ScrollView(this).apply {
            isFillViewport = true
            addView(content)
        }, DrawerLayout.LayoutParams(-1, -1))
""","""        homeScroll = ScrollView(this).apply {
            isFillViewport = true
            addView(content)
        }
        drawer.addView(homeScroll, DrawerLayout.LayoutParams(-1, -1))
""","home view retention")
rep('pickVideo.launch(arrayOf("video/mp4", "video/*"))','pickVideo.launch(arrayOf("video/*"))',"video picker")
rep('File.createTempFile("mp4_source_", ".mp4", cacheDir)','File.createTempFile("video_source_", ".bin", cacheDir)',"neutral temporary extension")
start=s.index("    private fun showHistory() {")
end=s.index("\n    private fun waitIfPaused()",start)
new="""    private fun showHistory() {
        if (showingHistory) return
        val prefs = getSharedPreferences("conversion_history", MODE_PRIVATE)
        val array = try { org.json.JSONArray(prefs.getString("items", "[]")) } catch (_: Exception) { org.json.JSONArray() }
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(246, 248, 252))
            setPadding(dp(20), dp(28), dp(20), dp(24))
        }
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        top.addView(Button(this).apply {
            text = "‹ 返回"
            isAllCaps = false
            setOnClickListener { returnToHome() }
        }, LinearLayout.LayoutParams(dp(92), dp(44)))
        top.addView(TextView(this).apply {
            text = "转换历史"
            textSize = 23f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(31, 45, 68))
            gravity = Gravity.CENTER
        }, LinearLayout.LayoutParams(0, -2, 1f))
        page.addView(top, LinearLayout.LayoutParams(-1, dp(52)))
        page.addView(TextView(this).apply {
            text = "共 ${array.length()} 条记录 · 最多保存 100 条"
            textSize = 13f
            setTextColor(Color.rgb(105, 119, 142))
            setPadding(dp(4), dp(8), dp(4), dp(14))
        }, LinearLayout.LayoutParams(-1, -2))
        page.addView(Button(this).apply {
            text = "清空历史记录"
            isAllCaps = false
            setTextColor(Color.rgb(180, 74, 74))
            background = roundedSurface(Color.WHITE, 12, 0xFFE8DADA.toInt(), 1)
            setOnClickListener {
                AlertDialog.Builder(this@MainActivity)
                    .setTitle("清空转换历史？")
                    .setMessage("这只会删除应用内的历史记录，不会删除已经保存的 MP3 文件。")
                    .setNegativeButton("取消", null)
                    .setPositiveButton("清空") { _, _ ->
                        prefs.edit().remove("items").apply()
                        returnToHome()
                        showHistory()
                    }.show()
            }
        }, LinearLayout.LayoutParams(-1, dp(46)).apply { bottomMargin = dp(14) })
        if (array.length() == 0) {
            page.addView(TextView(this).apply {
                text = "暂无转换记录\\n完成一次视频转音频后，记录会显示在这里。"
                textSize = 15f
                gravity = Gravity.CENTER
                setTextColor(Color.rgb(112, 126, 148))
                setPadding(dp(20), dp(54), dp(20), dp(54))
                background = roundedSurface(Color.WHITE, 18, 0xFFE8EDF5.toInt(), 1)
            }, LinearLayout.LayoutParams(-1, -2))
        } else {
            val formatter = SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.getDefault())
            for (i in 0 until array.length()) {
                val item = array.optJSONObject(i) ?: continue
                val card = LinearLayout(this).apply {
                    orientation = LinearLayout.VERTICAL
                    setPadding(dp(16), dp(14), dp(16), dp(14))
                    background = roundedSurface(Color.WHITE, 16, 0xFFE8EDF5.toInt(), 1)
                    elevation = dp(1).toFloat()
                    isClickable = true
                    isFocusable = true
                    setOnClickListener {
                        try {
                            val uri = Uri.parse(item.optString("uri"))
                            val intent = Intent(Intent.ACTION_VIEW).apply {
                                setDataAndType(uri, "audio/mpeg")
                                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            }
                            startActivity(Intent.createChooser(intent, "打开 MP3"))
                        } catch (e: Exception) {
                            status.text = "无法打开该文件；它可能已被移动或删除。"
                            logException("Open history item failed", e)
                        }
                    }
                }
                card.addView(TextView(this).apply {
                    text = item.optString("name", "audio.mp3")
                    textSize = 16f
                    setTypeface(typeface, android.graphics.Typeface.BOLD)
                    setTextColor(Color.rgb(38, 54, 80))
                }, LinearLayout.LayoutParams(-1, -2))
                card.addView(TextView(this).apply {
                    text = formatter.format(Date(item.optLong("time")))
                    textSize = 12f
                    setTextColor(Color.rgb(105, 119, 142))
                    setPadding(0, dp(7), 0, dp(5))
                }, LinearLayout.LayoutParams(-1, -2))
                card.addView(TextView(this).apply {
                    text = item.optString("path", "保存位置未知")
                    textSize = 12f
                    setTextColor(Color.rgb(125, 139, 159))
                }, LinearLayout.LayoutParams(-1, -2))
                page.addView(card, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) })
            }
        }
        val scroll = ScrollView(this).apply { isFillViewport = true; addView(page) }
        drawer.removeViewAt(0)
        drawer.addView(scroll, 0, DrawerLayout.LayoutParams(-1, -1))
        showingHistory = true
    }

    private fun returnToHome() {
        if (!showingHistory) return
        drawer.removeViewAt(0)
        drawer.addView(homeScroll, 0, DrawerLayout.LayoutParams(-1, -1))
        showingHistory = false
    }

    @Deprecated("Deprecated in Android API")
    override fun onBackPressed() {
        if (showingHistory) returnToHome() else super.onBackPressed()
    }
"""
s=s[:start]+new+s[end:]
s=s.replace("MP4 转 MP3","视频音频提取器").replace("MP4 TO MP3","VIDEO AUDIO EXTRACTOR")
s=s.replace("MP4转MP3-错误诊断日志.txt","视频音频提取器-错误诊断日志.txt")
g=root/"app/build.gradle.kts"
gs=g.read_text(encoding="utf-8")
if "versionCode = 8" not in gs or 'versionName = "1.5.0"' not in gs:
    raise SystemExit("Unexpected base version; refusing unsafe version bump")
gs=gs.replace("versionCode = 8","versionCode = 9",1).replace('versionName = "1.5.0"','versionName = "1.5.1"',1)
g.write_text(gs,encoding="utf-8")
manifest=root/"app/src/main/AndroidManifest.xml"
ms=manifest.read_text(encoding="utf-8").replace('android:label="MP4 转 MP3"','android:label="视频音频提取器"')
manifest.write_text(ms,encoding="utf-8")
for f in [root/"README.md",root/"README-1.5.0.md"]:
    if f.exists():
        t=f.read_text(encoding="utf-8").replace("MP4 转 MP3 1.5.0","视频音频提取器 1.5.1")
        f.write_text(t,encoding="utf-8")
main.write_text(s,encoding="utf-8")
