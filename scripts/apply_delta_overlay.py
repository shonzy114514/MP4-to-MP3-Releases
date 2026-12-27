#!/usr/bin/env python3
from pathlib import Path

root = Path("project")
main = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
s = main.read_text(encoding="utf-8")
s = s.replace('''                            manager.getUriForDownloadedFile(id)?.let { installDownloadedApk(it) }
                            return
''', '''                            manager.getUriForDownloadedFile(id)?.let { uri ->
                                worker.execute {
                                    try {
                                        val expected = latestTargetApkSha256
                                        require(expected.matches(Regex("(?i)[0-9a-f]{64}"))) {
                                            "更新元数据缺少有效的完整 APK SHA-256，已阻止安装"
                                        }
                                        require(sha256(uri) == expected) {
                                            "完整 APK SHA-256 校验失败"
                                        }
                                        runOnUiThread { installDownloadedApk(uri) }
                                    } catch (e: Exception) {
                                        logException("Full APK verification failed", e)
                                        runOnUiThread {
                                            updateStatus.text = "完整安装包校验失败，已阻止安装。"
                                        }
                                    }
                                }
                            }
                            return
''')
s = s.replace("import androidx.activity.ComponentActivity\n", "import androidx.activity.ComponentActivity\nimport androidx.core.content.FileProvider\nimport com.cundong.utils.PatchUtils\n")
s = s.replace("import java.util.concurrent.atomic.AtomicBoolean\n", "import java.util.concurrent.atomic.AtomicBoolean\nimport java.security.MessageDigest\n")
s = s.replace('    private var latestApkUrl = ""\n', '''    private var latestApkUrl = ""
    private var latestPatchUrl = ""
    private var latestPatchSha256 = ""
    private var latestOldApkSha256 = ""
    private var latestTargetApkSha256 = ""
    private var latestPatchFromCode = -1L
    private var latestPatchToCode = -1L
''')
s = s.replace('    private var pendingInstallUri: Uri? = null\n', '    private var pendingInstallUri: Uri? = null\n    private var pendingRebuiltApk: File? = null\n')
old = '''                val apk = json.getString("apkUrl")
                require(apk.startsWith("https://github.com/")) { "下载地址必须是 GitHub HTTPS 地址" }
                val current = if (android.os.Build.VERSION.SDK_INT >= 28) {
                    packageManager.getPackageInfo(packageName, 0).longVersionCode
                } else {
                    @Suppress("DEPRECATION")
                    packageManager.getPackageInfo(packageName, 0).versionCode.toLong()
                }
                latestVersionName = remoteName
                latestChangelog = "$title\\n\\n$changelog"
                latestApkUrl = apk
'''
new = '''                val apk = json.getString("apkUrl")
                require(apk.startsWith("https://github.com/")) { "下载地址必须是 GitHub HTTPS 地址" }
                val currentInfo = packageManager.getPackageInfo(packageName, 0)
                val current = if (android.os.Build.VERSION.SDK_INT >= 28) currentInfo.longVersionCode else {
                    @Suppress("DEPRECATION")
                    currentInfo.versionCode.toLong()
                }
                latestPatchUrl = ""
                latestPatchSha256 = ""
                latestOldApkSha256 = ""
                latestTargetApkSha256 = json.optString("apkSha256", "").lowercase(Locale.US)
                latestPatchFromCode = -1L
                latestPatchToCode = -1L
                val patches = json.optJSONArray("patches")
                if (patches != null) for (i in 0 until patches.length()) {
                    val patch = patches.optJSONObject(i) ?: continue
                    val from = patch.optLong("fromVersionCode", -1L)
                    val to = patch.optLong("toVersionCode", -1L)
                    val patchUrl = patch.optString("patchUrl", "")
                    val patchHash = patch.optString("patchSha256", "")
                    val oldHash = patch.optString("oldApkSha256", "")
                    val targetHash = patch.optString("targetApkSha256", "")
                    if (from == current && to == remoteCode && patchUrl.startsWith("https://github.com/") &&
                        patchHash.matches(Regex("(?i)[0-9a-f]{64}")) && oldHash.matches(Regex("(?i)[0-9a-f]{64}")) &&
                        targetHash.matches(Regex("(?i)[0-9a-f]{64}"))) {
                        latestPatchUrl = patchUrl
                        latestPatchSha256 = patchHash.lowercase(Locale.US)
                        latestOldApkSha256 = oldHash.lowercase(Locale.US)
                        latestTargetApkSha256 = targetHash.lowercase(Locale.US)
                        latestPatchFromCode = from
                        latestPatchToCode = to
                        break
                    }
                }
                latestVersionName = remoteName
                latestChangelog = "$title\\n\\n$changelog"
                latestApkUrl = apk
'''
if old not in s:
    raise SystemExit("metadata anchor not found; refusing partial patch")
s = s.replace(old, new)
old_start = '''    private fun downloadUpdate() {
        try {
            val request = DownloadManager.Request(Uri.parse(latestApkUrl)).apply {
'''
new_start = '''    private fun downloadUpdate() {
        if (latestPatchUrl.isNotBlank()) {
            updateButton.isEnabled = false
            updateProgress.visibility = View.VISIBLE
            updateProgress.isIndeterminate = true
            updateStatus.text = "正在下载差分补丁…"
            worker.execute {
                try {
                    val oldApk = File(packageManager.getApplicationInfo(packageName, 0).sourceDir)
                    require(sha256(oldApk) == latestOldApkSha256) { "本机 APK 与补丁基准版本不一致" }
                    val patchFile = File(cacheDir, "update-$latestPatchFromCode-$latestPatchToCode.patch")
                    val rebuiltApk = File(cacheDir, "update-$latestVersionName-rebuilt.apk")
                    patchFile.delete()
                    rebuiltApk.delete()
                    downloadToFile(latestPatchUrl, patchFile) { done, total -> runOnUiThread {
                        if (total > 0L) {
                            updateProgress.isIndeterminate = false
                            updateProgress.max = 100
                            updateProgress.progress = (done * 100L / total).toInt()
                            updateStatus.text = "正在下载差分补丁：${done / 1024} KB / ${total / 1024} KB"
                        }
                    } }
                    require(sha256(patchFile) == latestPatchSha256) { "补丁 SHA-256 校验失败" }
                    runOnUiThread { updateStatus.text = "补丁下载完成，正在合成新版 APK…" }
                    val result = PatchUtils.patch(oldApk.absolutePath, rebuiltApk.absolutePath, patchFile.absolutePath)
                    require(result == PatchUtils.SUCCESS) { "补丁合成失败，错误码：$result" }
                    require(sha256(rebuiltApk) == latestTargetApkSha256) { "合成 APK SHA-256 校验失败" }
                    val archive = packageManager.getPackageArchiveInfo(rebuiltApk.absolutePath, 0) ?: error("合成文件不是有效 APK")
                    require(archive.packageName == packageName) { "合成 APK 包名不匹配" }
                    val rebuiltCode = if (android.os.Build.VERSION.SDK_INT >= 28) archive.longVersionCode else {
                        @Suppress("DEPRECATION")
                        archive.versionCode.toLong()
                    }
                    require(rebuiltCode == latestPatchToCode) { "合成 APK 版本号不匹配" }
                    patchFile.delete()
                    runOnUiThread {
                        updateButton.isEnabled = true
                        updateProgress.visibility = View.GONE
                        updateStatus.text = "差分更新完成，准备安装…"
                        installRebuiltApk(rebuiltApk)
                    }
                } catch (e: Exception) {
                    logException("Delta update failed; falling back to full APK", e)
                    runOnUiThread {
                        updateButton.isEnabled = true
                        updateProgress.visibility = View.GONE
                        updateStatus.text = "差分更新不可用，改为下载完整安装包…"
                        downloadFullApkUpdate()
                    }
                }
            }
            return
        }
        downloadFullApkUpdate()
    }

    private fun downloadFullApkUpdate() {
        try {
            val request = DownloadManager.Request(Uri.parse(latestApkUrl)).apply {
'''
if old_start not in s:
    raise SystemExit("download anchor not found; refusing partial patch")
s = s.replace(old_start, new_start)
marker = "    private fun installDownloadedApk(uri: Uri) {\n"
helpers = '''    private fun downloadToFile(url: String, destination: File, onProgress: (Long, Long) -> Unit) {
        val connection = (URL(url).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15000
            readTimeout = 30000
            requestMethod = "GET"
            instanceFollowRedirects = true
        }
        try {
            require(connection.responseCode == HttpURLConnection.HTTP_OK) { "补丁服务器返回 HTTP ${connection.responseCode}" }
            val total = connection.contentLengthLong
            connection.inputStream.buffered().use { input ->
                FileOutputStream(destination).buffered().use { output ->
                    val buffer = ByteArray(64 * 1024)
                    var done = 0L
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        output.write(buffer, 0, count)
                        done += count
                        onProgress(done, total)
                    }
                    output.flush()
                }
            }
        } finally {
            connection.disconnect()
        }
    }

    private fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().buffered().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    private fun sha256(uri: Uri): String {
        val digest = MessageDigest.getInstance("SHA-256")
        contentResolver.openInputStream(uri)?.buffered()?.use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        } ?: error("无法读取下载的 APK")
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    private fun installRebuiltApk(file: File) {
        pendingInstallUri = null
        pendingRebuiltApk = file
        if (android.os.Build.VERSION.SDK_INT >= 26 && !packageManager.canRequestPackageInstalls()) {
            updateStatus.text = "请允许本应用安装更新，然后返回应用。"
            try {
                startActivity(Intent(android.provider.Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:$packageName")))
            } catch (e: Exception) {
                logException("Open install permission settings failed", e)
            }
            return
        }
        try {
            val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", file)
            startActivity(Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            })
            pendingRebuiltApk = null
            updateStatus.text = "已打开系统安装界面，请确认安装。"
        } catch (e: Exception) {
            logException("Open rebuilt APK installer failed", e)
            updateStatus.text = "无法打开系统安装程序：${e.localizedMessage ?: "未知错误"}"
        }
    }

'''
if marker not in s:
    raise SystemExit("installer anchor not found")
s = s.replace(marker, helpers + marker)
old_resume = '''    override fun onResume() {
        super.onResume()
        pendingInstallUri?.let { uri ->
            if (android.os.Build.VERSION.SDK_INT < 26 || packageManager.canRequestPackageInstalls()) installDownloadedApk(uri)
        }
    }
'''
new_resume = '''    override fun onResume() {
        super.onResume()
        pendingInstallUri?.let { uri ->
            if (android.os.Build.VERSION.SDK_INT < 26 || packageManager.canRequestPackageInstalls()) installDownloadedApk(uri)
        }
        pendingRebuiltApk?.let { file ->
            if (android.os.Build.VERSION.SDK_INT < 26 || packageManager.canRequestPackageInstalls()) installRebuiltApk(file)
        }
    }
'''
if old_resume not in s:
    raise SystemExit("resume anchor not found")
s = s.replace(old_resume, new_resume)
main.write_text(s, encoding="utf-8")

manifest = root / "app/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
provider = '''        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/file_paths" />
        </provider>
'''
if "androidx.core.content.FileProvider" not in m:
    import re
    activity = re.search(r"(?m)^([ \t]*)<activity\b", m)
    if not activity:
        raise SystemExit("manifest activity anchor not found; refusing partial patch")
    indent = activity.group(1)
    provider_block = provider.replace("        ", indent)
    m = m[:activity.start()] + provider_block + m[activity.start():]
manifest.write_text(m, encoding="utf-8")

paths = root / "app/src/main/res/xml/file_paths.xml"
paths.parent.mkdir(parents=True, exist_ok=True)
paths.write_text('''<?xml version="1.0" encoding="utf-8"?>
<paths xmlns:android="http://schemas.android.com/apk/res/android">
    <cache-path name="update_apks" path="." />
</paths>
''', encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
anchor = "dependencies {"
if anchor not in g:
    raise SystemExit("Gradle dependencies anchor not found; refusing partial patch")
deps = []
if 'implementation(files("libs/smartappupdates-2.0.0.aar"))' not in g:
    deps.append('    implementation(files("libs/smartappupdates-2.0.0.aar"))')
if 'implementation("androidx.core:core:1.15.0")' not in g:
    deps.append('    implementation("androidx.core:core:1.15.0")')
if deps:
    g = g.replace(anchor, anchor + "\n" + "\n".join(deps), 1)
if 'implementation(files("libs/smartappupdates-2.0.0.aar"))' not in g:
    raise SystemExit("SmartAppUpdates dependency insertion failed")
if 'implementation("androidx.core:core:1.15.0")' not in g:
    raise SystemExit("AndroidX Core dependency insertion failed")
gradle.write_text(g, encoding="utf-8")
print("Delta-update overlay applied.")
