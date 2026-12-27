#!/usr/bin/env python3
"""Apply the 1.4.2 visual refresh to the released Android source tree."""
from pathlib import Path

main = Path("project/app/src/main/java/com/shonzy/mp3converter/MainActivity.kt")
s = main.read_text(encoding="utf-8")
s = s.replace("import android.content.Context\n", "import android.content.Context\nimport android.graphics.Color\nimport android.graphics.drawable.GradientDrawable\n")
start = s.index("        drawer = DrawerLayout(this)")
end_marker = "        setContentView(drawer)"
end = s.index(end_marker, start) + len(end_marker)

new_ui = r'''        window.statusBarColor = Color.rgb(246, 248, 252)
        window.navigationBarColor = Color.rgb(246, 248, 252)
        if (android.os.Build.VERSION.SDK_INT >= 23) {
            window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
        }

        drawer = DrawerLayout(this)
        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(22), dp(42), dp(22), dp(32))
            setBackgroundColor(Color.rgb(246, 248, 252))
            layoutParams = ViewGroup.LayoutParams(-1, -1)
        }

        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val menuButton = Button(this).apply {
            text = "☰"
            textSize = 20f
            setTextColor(Color.rgb(42, 57, 83))
            contentDescription = "打开侧栏"
            background = roundedSurface(Color.WHITE, 16, 0xFFE5EAF2.toInt(), 1)
            elevation = dp(2).toFloat()
            setPadding(0, 0, 0, 0)
            setOnClickListener { drawer.openDrawer(Gravity.START) }
        }
        header.addView(menuButton, LinearLayout.LayoutParams(dp(52), dp(48)))
        val title = TextView(this).apply {
            text = "MP4 转 MP3"
            textSize = 29f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(31, 45, 68))
            gravity = Gravity.CENTER
            letterSpacing = 0.015f
        }
        header.addView(title, LinearLayout.LayoutParams(0, -2, 1f))
        header.addView(View(this), LinearLayout.LayoutParams(dp(52), dp(48)))

        val subtitle = TextView(this).apply {
            text = "轻松提取视频中的音频\n本地转换 · 无需上传 · 无广告"
            textSize = 14f
            gravity = Gravity.CENTER
            setLineSpacing(dp(5).toFloat(), 1f)
            setTextColor(Color.rgb(105, 119, 142))
            setPadding(dp(8), dp(18), dp(8), dp(28))
        }

        pickButton = Button(this).apply {
            text = "选择 MP4 并转换"
            textSize = 17f
            isAllCaps = false
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.WHITE)
            background = roundedSurface(Color.rgb(55, 112, 224), 18)
            elevation = dp(3).toFloat()
            minHeight = dp(58)
            setOnClickListener {
                if (!isConverting.get()) {
                    logLine("User opened document picker")
                    pickVideo.launch(arrayOf("video/mp4", "video/*"))
                }
            }
        }

        progress = ProgressBar(this).apply { visibility = View.GONE }
        progressText = TextView(this).apply {
            text = ""
            textSize = 13f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(91, 111, 143))
            setPadding(0, dp(8), 0, 0)
        }
        status = TextView(this).apply {
            text = "选择一个 MP4 文件，开始提取音频。"
            textSize = 15f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(54, 70, 96))
            setPadding(dp(8), dp(18), dp(8), dp(12))
        }
        savedFileText = TextView(this).apply {
            text = "转换完成后，文件名称和保存位置会显示在这里。"
            textSize = 13f
            setTextColor(Color.rgb(103, 117, 139))
            setLineSpacing(dp(4).toFloat(), 1f)
            setPadding(dp(16), dp(8), dp(16), dp(16))
        }
        previewButton = Button(this).apply {
            text = "预览 MP3"
            textSize = 15f
            isAllCaps = false
            setTextColor(Color.rgb(45, 91, 174))
            background = roundedSurface(Color.rgb(239, 245, 255), 14)
            isEnabled = false
            setOnClickListener { openSavedAudio() }
        }
        locationButton = Button(this).apply {
            text = "查看文件位置"
            textSize = 15f
            isAllCaps = false
            setTextColor(Color.rgb(65, 82, 109))
            background = roundedSurface(Color.rgb(245, 247, 251), 14, 0xFFE3E9F2.toInt(), 1)
            isEnabled = false
            setOnClickListener { openDownloadFolder() }
        }
        updateButton = Button(this).apply {
            text = "检查应用更新"
            isAllCaps = false
            setOnClickListener { checkForUpdates() }
        }
        updateStatus = TextView(this).apply {
            text = "版本 1.4.1 · 可手动检查更新"
            textSize = 13f
            setTextColor(Color.rgb(95, 109, 132))
            setPadding(0, dp(12), 0, dp(8))
        }
        updateProgress = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            visibility = View.GONE
            max = 100
        }
        exportLogButton = Button(this).apply {
            text = "导出诊断日志"
            isAllCaps = false
            setOnClickListener {
                logLine("User requested diagnostic log export")
                exportLog.launch("MP4转MP3-诊断日志.txt")
            }
        }

        content.addView(header, LinearLayout.LayoutParams(-1, -2))
        content.addView(subtitle, LinearLayout.LayoutParams(-1, -2))
        content.addView(pickButton, LinearLayout.LayoutParams(-1, dp(58)))
        content.addView(progress, LinearLayout.LayoutParams(-2, -2).apply { topMargin = dp(18) })
        content.addView(progressText, LinearLayout.LayoutParams(-1, -2))

        val resultCard = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = roundedSurface(Color.WHITE, 20, 0xFFE8EDF5.toInt(), 1)
            elevation = dp(2).toFloat()
            setPadding(dp(8), dp(8), dp(8), dp(14))
        }
        val resultHeading = TextView(this).apply {
            text = "转换结果"
            textSize = 16f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(39, 55, 81))
            setPadding(dp(16), dp(12), dp(16), dp(2))
        }
        resultCard.addView(resultHeading, LinearLayout.LayoutParams(-1, -2))
        resultCard.addView(status, LinearLayout.LayoutParams(-1, -2))
        resultCard.addView(savedFileText, LinearLayout.LayoutParams(-1, -2))
        resultCard.addView(previewButton, LinearLayout.LayoutParams(-1, dp(50)).apply {
            leftMargin = dp(10); rightMargin = dp(10); topMargin = dp(4)
        })
        resultCard.addView(locationButton, LinearLayout.LayoutParams(-1, dp(50)).apply {
            leftMargin = dp(10); rightMargin = dp(10); topMargin = dp(10)
        })
        content.addView(resultCard, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(30) })

        val footer = TextView(this).apply {
            text = "MP4 TO MP3  ·  简单、快速、纯本地"
            textSize = 11f
            letterSpacing = 0.08f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(157, 168, 185))
            setPadding(0, dp(28), 0, dp(12))
        }
        content.addView(footer, LinearLayout.LayoutParams(-1, -2))

        val sidePanel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(36), dp(20), dp(20))
            setBackgroundColor(Color.rgb(247, 249, 252))
            addView(TextView(this@MainActivity).apply {
                text = "菜单"
                textSize = 22f
                setTypeface(typeface, android.graphics.Typeface.BOLD)
                setTextColor(Color.rgb(31, 45, 68))
            }, LinearLayout.LayoutParams(-1, dp(56)))
            addView(updateButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(12) })
            addView(updateStatus, LinearLayout.LayoutParams(-1, -2))
            addView(updateProgress, LinearLayout.LayoutParams(-1, dp(6)))
            addView(Button(this@MainActivity).apply {
                text = "导出诊断日志"
                isAllCaps = false
                setOnClickListener {
                    drawer.closeDrawer(Gravity.START)
                    logLine("User requested diagnostic log export")
                    exportLog.launch("MP4转MP3-诊断日志.txt")
                }
            }, LinearLayout.LayoutParams(-1, dp(50)))
            addView(TextView(this@MainActivity).apply {
                text = "版本 1.4.2 · 本地转换与智能更新"
                textSize = 12f
                setTextColor(Color.rgb(125, 139, 159))
                setPadding(0, dp(24), 0, 0)
            })
        }
        drawer.addView(ScrollView(this).apply {
            isFillViewport = true
            addView(content)
        }, DrawerLayout.LayoutParams(-1, -1))
        drawer.addView(sidePanel, DrawerLayout.LayoutParams(dp(300), -1, Gravity.START))
        setContentView(drawer)'''
s = s[:start] + new_ui + s[end:]

helper_anchor = "    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()"
helpers = '''    private fun roundedSurface(
        color: Int,
        radiusDp: Int,
        strokeColor: Int? = null,
        strokeWidthDp: Int = 0
    ): GradientDrawable = GradientDrawable().apply {
        setColor(color)
        cornerRadius = dp(radiusDp).toFloat()
        if (strokeColor != null && strokeWidthDp > 0) {
            setStroke(dp(strokeWidthDp), strokeColor)
        }
    }

'''
if "private fun roundedSurface(" not in s:
    s = s.replace(helper_anchor, helpers + helper_anchor)

s = s.replace('savedFileText.text = "文件：$name\\\\n位置：$path"', 'savedFileText.text = "文件：$name\\n位置：$path"')
s = s.replace('text = "版本 1.4.1 · 可手动检查更新"', 'text = "版本 1.4.2 · 可手动检查更新"')
s = s.replace('appendLine("App version: 1.4.0-update-center")', 'appendLine("App version: 1.4.2")')
main.write_text(s, encoding="utf-8")

gradle = Path("project/app/build.gradle.kts")
g = gradle.read_text(encoding="utf-8")
g = g.replace('versionName = "1.4.1"', 'versionName = "1.4.2"')
gradle.write_text(g, encoding="utf-8")
print("1.4.2 UI refresh applied.")
