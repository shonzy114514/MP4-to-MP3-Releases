#!/usr/bin/env python3
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("usage: apply_settings_patch.py <project-root>")
root = Path(sys.argv[1])
p = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
s = p.read_text(encoding="utf-8")

def rep(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected one match, found {n}")
    s = s.replace(old, new, 1)

rep(
    "    private lateinit var languageButton: Button\n",
    "    private lateinit var languageButton: Button\n    private lateinit var settingsButton: Button\n",
    "settings field",
)
rep(
'''        languageButton = Button(this).apply {
            text = "语言 / Language"
            isAllCaps = false
            setOnClickListener { drawer.closeDrawer(Gravity.START); chooseLanguage() }
        }
''',
'''        languageButton = Button(this).apply {
            text = "更改语言"
            isAllCaps = false
        }
        settingsButton = Button(this).apply {
            text = "设置"
            isAllCaps = false
            setOnClickListener { drawer.closeDrawer(Gravity.START); showSettings() }
        }
''',
    "settings button",
)
rep(
'''            addView(historyButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(12) })
            addView(languageButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
            addView(webButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
            addView(updateButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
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
''',
'''            addView(historyButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(12) })
            addView(settingsButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
            addView(webButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
            addView(updateButton, LinearLayout.LayoutParams(-1, dp(50)).apply { topMargin = dp(8) })
            addView(updateStatus, LinearLayout.LayoutParams(-1, -2))
            addView(updateProgress, LinearLayout.LayoutParams(-1, dp(6)))
''',
    "sidebar settings",
)
rep(
'''                "language" to listOf("语言 / Language", "語言 / Language", "Language", "言語", "언어", "Langue", "Sprache", "Idioma", "Язык", "Idioma"),
''',
'''                "settings" to listOf("设置", "設定", "Settings", "設定", "설정", "Paramètres", "Einstellungen", "Ajustes", "Настройки", "Configurações"),
''',
    "sidebar settings label",
)
rep(
'''        languageButton.text = text("language")
        webButton.text = text("web")
''',
'''        settingsButton.text = text("settings")
        webButton.text = text("web")
''',
    "apply settings label",
)
rep(
'''        exportLogButton.text = text("log")
''',
'''        // The export action is displayed inside the Settings dialog.
''',
    "move log action",
)
rep(
'''    private fun chooseLanguage() {
''',
'''    private fun languageDisplayName(): String {
        val names = mapOf(
            "zh-CN" to "简体中文", "zh-TW" to "繁體中文", "en" to "English", "ja" to "日本語",
            "ko" to "한국어", "fr" to "Français", "de" to "Deutsch", "es" to "Español",
            "ru" to "Русский", "pt" to "Português"
        )
        return names[currentLanguage] ?: "简体中文"
    }

    private fun settingsText(key: String): String {
        val table = mapOf(
            "settings" to listOf("设置", "設定", "Settings", "設定", "설정", "Paramètres", "Einstellungen", "Ajustes", "Настройки", "Configurações"),
            "current" to listOf("当前语言", "目前語言", "Current language", "現在の言語", "현재 언어", "Langue actuelle", "Aktuelle Sprache", "Idioma actual", "Текущий язык", "Idioma atual"),
            "change" to listOf("更改语言", "更改語言", "Change language", "言語を変更", "언어 변경", "Changer de langue", "Sprache ändern", "Cambiar idioma", "Изменить язык", "Alterar idioma"),
            "export" to listOf("导出错误日志", "匯出錯誤記錄", "Export error log", "エラーログをエクスポート", "오류 로그 내보내기", "Exporter le journal d’erreurs", "Fehlerprotokoll exportieren", "Exportar registro de errores", "Экспорт журнала ошибок", "Exportar log de erros"),
            "description" to listOf("导出应用运行记录、转换异常和崩溃堆栈，便于排查问题。", "匯出應用程式運行記錄、轉換異常與崩潰堆疊，方便排查問題。", "Export app activity, conversion errors and crash details to help troubleshoot issues.", "アプリの動作記録、変換エラー、クラッシュ情報を出力して問題の調査に役立てます。", "문제 해결을 위해 앱 실행 기록, 변환 오류 및 충돌 정보를 내보냅니다.", "Exportez l’activité de l’application, les erreurs de conversion et les détails des plantages.", "Exportiert App-Aktivitäten, Konvertierungsfehler und Absturzdaten zur Fehlersuche.", "Exporta actividad de la aplicación, errores de conversión y detalles de fallos.", "Экспортирует действия приложения, ошибки конвертации и сведения о сбоях.", "Exporta atividades do app, erros de conversão e detalhes de falhas."),
            "privacy" to listOf("注意：日志可能包含文件名、存储路径和设备系统信息。分享前请先检查导出的文件。", "注意：記錄可能包含檔案名稱、儲存路徑與裝置系統資訊。分享前請先檢查匯出的檔案。", "Note: logs may contain file names, storage paths and device details. Review the exported file before sharing it.", "ログにはファイル名、保存先、端末情報が含まれる場合があります。共有前に内容を確認してください。", "로그에는 파일 이름, 저장 경로 및 기기 정보가 포함될 수 있습니다. 공유 전에 확인하세요.", "Les journaux peuvent contenir des noms de fichiers, chemins et informations sur l’appareil. Vérifiez-les avant partage.", "Protokolle können Dateinamen, Speicherpfade und Geräteinformationen enthalten. Vor dem Teilen prüfen.", "Los registros pueden incluir nombres de archivos, rutas e información del dispositivo. Revísalos antes de compartirlos.", "Журналы могут содержать имена файлов, пути и сведения об устройстве. Проверьте файл перед отправкой.", "Os logs podem conter nomes de arquivos, caminhos e informações do dispositivo. Revise antes de compartilhar."),
            "close" to listOf("关闭", "關閉", "Close", "閉じる", "닫기", "Fermer", "Schließen", "Cerrar", "Закрыть", "Fechar")
        )
        val index = listOf("zh-CN", "zh-TW", "en", "ja", "ko", "fr", "de", "es", "ru", "pt").indexOf(currentLanguage).coerceAtLeast(0)
        return table[key]?.get(index) ?: key
    }

    private fun showSettings() {
        val panel = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(8), dp(22), dp(8))
        }
        panel.addView(TextView(this).apply {
            text = settingsText("current") + ": " + languageDisplayName()
            textSize = 15f
            setTextColor(Color.rgb(42, 57, 83))
            setPadding(0, dp(4), 0, dp(12))
        }, LinearLayout.LayoutParams(-1, -2))
        languageButton.text = settingsText("change")
        panel.addView(languageButton, LinearLayout.LayoutParams(-1, dp(50)))
        panel.addView(TextView(this).apply {
            text = settingsText("description")
            textSize = 13f
            setTextColor(Color.rgb(105, 119, 142))
            setPadding(0, dp(16), 0, dp(8))
        }, LinearLayout.LayoutParams(-1, -2))
        exportLogButton.text = settingsText("export")
        panel.addView(exportLogButton, LinearLayout.LayoutParams(-1, dp(50)))
        panel.addView(TextView(this).apply {
            text = settingsText("privacy")
            textSize = 12f
            setTextColor(Color.rgb(145, 104, 65))
            setPadding(0, dp(10), 0, 0)
        }, LinearLayout.LayoutParams(-1, -2))

        val dialog = AlertDialog.Builder(this)
            .setTitle(settingsText("settings"))
            .setView(panel)
            .setNegativeButton(settingsText("close"), null)
            .create()
        languageButton.setOnClickListener {
            dialog.dismiss()
            chooseLanguage()
        }
        exportLogButton.setOnClickListener {
            dialog.dismiss()
            logLine("User requested error/diagnostic log export")
            exportLog.launch("MP4转MP3-错误诊断日志.txt")
        }
        dialog.show()
    }

    private fun chooseLanguage() {
''',
    "settings dialog implementation",
)

p.write_text(s, encoding="utf-8")

manifest = root / "app/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
if "xmlns:tools=" not in m:
    m = m.replace(
        'xmlns:android="http://schemas.android.com/apk/res/android"',
        'xmlns:android="http://schemas.android.com/apk/res/android" xmlns:tools="http://schemas.android.com/tools"',
        1,
    )
if 'tools:replace="android:allowBackup,android:label"' not in m:
    m = m.replace(
        "<application\n",
        '<application\n        tools:replace="android:allowBackup,android:label"\n',
        1,
    )
if 'tools:replace="android:allowBackup,android:label"' not in m:
    raise SystemExit("Could not apply manifest merge overrides")
manifest.write_text(m, encoding="utf-8")
