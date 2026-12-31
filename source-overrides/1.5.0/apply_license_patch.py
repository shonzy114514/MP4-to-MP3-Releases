#!/usr/bin/env python3
from pathlib import Path
import sys

if len(sys.argv) != 3:
    raise SystemExit("usage: apply_license_patch.py <project-root> <repository-root>")
project = Path(sys.argv[1])
repo = Path(sys.argv[2])

license_text = (repo / "LICENSE").read_text(encoding="utf-8")
notices = (repo / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

(project / "LICENSE").write_text(license_text, encoding="utf-8")
(project / "THIRD_PARTY_NOTICES.md").write_text(notices, encoding="utf-8")
(project / "THIRD_PARTY_LICENSES").mkdir(parents=True, exist_ok=True)
(project / "THIRD_PARTY_LICENSES" / "Apache-2.0.txt").write_text(
    (repo / "THIRD_PARTY_LICENSES" / "Apache-2.0.txt").read_text(encoding="utf-8"),
    encoding="utf-8",
)
assets = project / "app/src/main/assets"
assets.mkdir(parents=True, exist_ok=True)
(assets / "LICENSE.txt").write_text(license_text, encoding="utf-8")

main = project / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
s = main.read_text(encoding="utf-8")
anchor = '''        val dialog = AlertDialog.Builder(this)
            .setTitle(settingsText("settings"))'''
if s.count(anchor) != 1:
    raise SystemExit(f"settings dialog anchor expected once, found {s.count(anchor)}")
legal_ui = '''        panel.addView(TextView(this).apply {
            text = "MP4 转 MP3 1.5.0  Copyright © 2026 shonzy114514\\\\nLicensed under GNU GPL version 3. This program comes WITHOUT ANY WARRANTY. 查看完整许可证："
            textSize = 11f
            setTextColor(Color.rgb(105, 119, 142))
            setPadding(0, dp(14), 0, dp(6))
        }, LinearLayout.LayoutParams(-1, -2))
        panel.addView(Button(this).apply {
            text = "查看 GPL-3.0 许可证"
            isAllCaps = false
            setOnClickListener { showOpenSourceLicense() }
        }, LinearLayout.LayoutParams(-1, dp(46)))

'''
s = s.replace(anchor, legal_ui + anchor, 1)
method_anchor = '''    private fun chooseLanguage() {
'''
method = '''    private fun showOpenSourceLicense() {
        val licenseText = assets.open("LICENSE.txt").bufferedReader().use { it.readText() }
        val content = ScrollView(this).apply {
            addView(TextView(this@MainActivity).apply {
                text = licenseText
                textSize = 12f
                setTextColor(Color.rgb(45, 55, 72))
                setPadding(dp(16), dp(12), dp(16), dp(12))
            })
        }
        AlertDialog.Builder(this)
            .setTitle("GNU General Public License v3")
            .setView(content)
            .setPositiveButton("关闭", null)
            .show()
    }

'''
if s.count(method_anchor) != 1:
    raise SystemExit(f"language method anchor expected once, found {s.count(method_anchor)}")
s = s.replace(method_anchor, method + method_anchor, 1)
main.write_text(s, encoding="utf-8")

readme = project / "README-1.5.0.md"
if readme.exists():
    text = readme.read_text(encoding="utf-8")
    if "## 许可证与第三方组件" not in text:
        text += """

## 许可证与第三方组件

本项目 1.5.0 组合应用按 GNU GPL version 3 发布，完整文本见项目根目录 LICENSE。设置页面提供许可证查看入口。分发 APK 时，应在同一下载位置提供对应完整源码包。

LAME Android wrapper 固定在 revision 9406e22a3fa7f19b6cd1af93030397287490bb13，其上游 README 声明采用 GPL version 3 或任何后续版本。对应源码归档随正式版源码包提供。SmartAppUpdates 2.0.0 AAR 按上游 Apache License 2.0 声明使用，许可证文本见 THIRD_PARTY_LICENSES/Apache-2.0.txt。其他第三方组件的版权与许可声明均应保留。

本项目修改记录：设置页面整合、许可证展示和本次 1.5.0 发布打包改动由本项目维护者于 2026-12-31 完成。未经法律专业审查，本说明不构成法律意见。
"""
    readme.write_text(text, encoding="utf-8")
