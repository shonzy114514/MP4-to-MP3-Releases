from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
if not main.is_file():
    raise SystemExit(f"Android MainActivity.kt not found: {main}")
source = main.read_text(encoding="utf-8")

gradle_file = root / "app/build.gradle.kts"
if not gradle_file.is_file():
    raise SystemExit(f"Android Gradle config not found: {gradle_file}")
gradle = gradle_file.read_text(encoding="utf-8")
if gradle.count("versionCode = 11") != 1 or gradle.count('versionName = "1.6.1"') != 1:
    raise SystemExit("Expected the published Android 1.6.1 version fields exactly once.")
gradle = gradle.replace("versionCode = 11", "versionCode = 12", 1)
gradle = gradle.replace('versionName = "1.6.1"', 'versionName = "1.7.0"', 1)
gradle_file.write_text(gradle, encoding="utf-8")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return text.replace(old, new, 1)


if "private fun roundedSurface(" not in source or "private fun dp(" not in source:
    raise SystemExit("Expected branded UI helpers roundedSurface() and dp() in Android 1.6.1 source.")

source = replace_once(source, 'text = "版本 1.6.0 · 可手动检查更新"', 'text = "版本 1.7.0 · 可手动检查更新"', "update Android update status version label")
source = replace_once(source, 'text = "版本 1.6.0 · 本地转换与智能更新"', 'text = "版本 1.7.0 · 本地转换与智能更新"', "update Android footer version label")

old_prompt = '''                        updateStatus.text = "发现新版本：$remoteName"
                        AlertDialog.Builder(this).setTitle(title).setMessage(latestChangelog)
                            .setNegativeButton("稍后", null)
                            .setPositiveButton("下载更新") { _, _ -> downloadUpdate() }.show()'''
new_prompt = '''                        updateStatus.text = "发现新版本：$remoteName"
                        val ignoredVersionCode = getSharedPreferences("update_prompt_preferences", MODE_PRIVATE)
                            .getLong("ignoredVersionCode", -1L)
                        if (ignoredVersionCode != remoteCode) {
                            showBrandedUpdateDialog(title, remoteName, remoteCode, latestChangelog)
                        } else {
                            updateStatus.text = "发现新版本：$remoteName（已关闭此版本提醒）"
                        }'''
source = replace_once(source, old_prompt, new_prompt, "replace default Android update alert")

helper_anchor = "    private fun downloadUpdate() {"
helper = '''    private fun showBrandedUpdateDialog(
        title: String,
        versionName: String,
        versionCode: Long,
        changelog: String
    ) {
        val dialog = android.app.Dialog(this)
        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(22), dp(22), dp(20))
            background = roundedSurface(Color.WHITE, 22, Color.rgb(226, 233, 243), 1)
        }
        card.addView(TextView(this).apply {
            text = "VIDEO AUDIO EXTRACTOR  ·  UPDATE"
            textSize = 10f
            letterSpacing = 0.08f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(78, 112, 164))
        }, LinearLayout.LayoutParams(-1, -2))
        card.addView(TextView(this).apply {
            text = "发现新版本"
            textSize = 23f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.rgb(31, 45, 68))
            setPadding(0, dp(10), 0, dp(3))
        }, LinearLayout.LayoutParams(-1, -2))
        card.addView(TextView(this).apply {
            text = "$title  ·  $versionName"
            textSize = 13f
            setTextColor(Color.rgb(105, 119, 142))
            setPadding(0, 0, 0, dp(14))
        }, LinearLayout.LayoutParams(-1, -2))

        val changelogText = TextView(this).apply {
            text = changelog
            textSize = 14f
            setTextColor(Color.rgb(58, 73, 98))
            setLineSpacing(dp(3).toFloat(), 1f)
            setPadding(dp(2), dp(2), dp(2), dp(2))
        }
        card.addView(ScrollView(this).apply {
            isFillViewport = false
            addView(changelogText)
        }, LinearLayout.LayoutParams(-1, dp(150)))

        card.addView(TextView(this).apply {
            text = "网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。若下载失败或速度异常，可尝试切换网络，或调整 VPN/代理设置后重试；关闭 VPN 并不保证一定能解决问题。"
            textSize = 11f
            setTextColor(Color.rgb(67, 86, 117))
            setLineSpacing(dp(2).toFloat(), 1f)
            setPadding(dp(12), dp(10), dp(12), dp(10))
            background = roundedSurface(Color.rgb(240, 245, 253), 12, Color.rgb(220, 230, 244), 1)
        }, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(14) })

        val update = Button(this).apply {
            text = "立即更新"
            isAllCaps = false
            textSize = 15f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(Color.WHITE)
            background = roundedSurface(Color.rgb(55, 112, 224), 13)
            setOnClickListener {
                dialog.dismiss()
                downloadUpdate()
            }
        }
        card.addView(update, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(18) })

        val secondaryActions = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        val later = Button(this).apply {
            text = "稍后提醒"
            isAllCaps = false
            textSize = 13f
            setTextColor(Color.rgb(54, 76, 108))
            background = roundedSurface(Color.rgb(242, 246, 251), 12, Color.rgb(224, 232, 242), 1)
            setOnClickListener {
                dialog.dismiss()
                updateStatus.text = "已暂缓更新；可在菜单中再次检查。"
            }
        }
        val ignore = Button(this).apply {
            text = "不再提醒此版本"
            isAllCaps = false
            textSize = 13f
            setTextColor(Color.rgb(86, 101, 124))
            background = roundedSurface(Color.rgb(248, 249, 252), 12, Color.rgb(230, 234, 241), 1)
            setOnClickListener {
                getSharedPreferences("update_prompt_preferences", MODE_PRIVATE).edit()
                    .putLong("ignoredVersionCode", versionCode)
                    .apply()
                dialog.dismiss()
                updateStatus.text = "已关闭版本 $versionName 的更新提醒；更高版本仍会提示。"
                logLine("Automatic update prompt suppressed for version $versionName ($versionCode)")
            }
        }
        secondaryActions.addView(later, LinearLayout.LayoutParams(0, dp(46), 1f).apply { rightMargin = dp(5) })
        secondaryActions.addView(ignore, LinearLayout.LayoutParams(0, dp(46), 1f).apply { leftMargin = dp(5) })
        card.addView(secondaryActions, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(8) })

        dialog.setContentView(card)
        dialog.setCancelable(true)
        dialog.setOnCancelListener {
            updateStatus.text = "已暂缓更新；可在菜单中再次检查。"
        }
        dialog.window?.setBackgroundDrawable(android.graphics.drawable.ColorDrawable(Color.TRANSPARENT))
        dialog.show()
        val maxWidth = dp(560)
        val preferredWidth = (resources.displayMetrics.widthPixels * 0.9f).toInt()
        dialog.window?.setLayout(minOf(maxWidth, preferredWidth), android.view.WindowManager.LayoutParams.WRAP_CONTENT)
    }

'''
source = replace_once(source, helper_anchor, helper + helper_anchor, "insert branded Android update dialog")
required = [
    "showBrandedUpdateDialog",
    "ignoredVersionCode",
    "不再提醒此版本",
    "稍后提醒",
    "立即更新",
    "网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。"
]
for token in required:
    if token not in source:
        raise SystemExit("Android update dialog verification failed: " + token)
main.write_text(source, encoding="utf-8")
print("Applied Android 1.7.0 branded update dialog and per-version suppression.")
