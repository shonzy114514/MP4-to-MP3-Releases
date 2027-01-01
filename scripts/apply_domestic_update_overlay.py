#!/usr/bin/env python3
from pathlib import Path
import json
import re
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/shonzy/mp3converter/MainActivity.kt"
if not main.is_file():
    raise SystemExit(f"Android MainActivity.kt not found: {main}")

source = main.read_text(encoding="utf-8")

# The feature branch builds the actual 1.6.0 candidate while production metadata
# on main remains at 1.5.1 until the release is explicitly approved.
gradle_file = root / "app/build.gradle.kts"
if not gradle_file.is_file():
    raise SystemExit(f"Android Gradle config not found: {gradle_file}")
gradle = gradle_file.read_text(encoding="utf-8")
if gradle.count("versionCode = 9") != 1 or gradle.count('versionName = "1.5.1"') != 1:
    raise SystemExit("Expected the published 1.5.1 Android version fields exactly once.")
gradle = gradle.replace("versionCode = 9", "versionCode = 10", 1)
gradle = gradle.replace('versionName = "1.5.1"', 'versionName = "1.6.0"', 1)
gradle_file.write_text(gradle, encoding="utf-8")
source = source.replace("1.5.1", "1.6.0")

def replace_once(text, old, new, label):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    return text.replace(old, new, 1)

source = replace_once(
    source,
    '''    private var latestApkUrl = ""
    private var latestPatchUrl = ""
    private var latestPatchSha256 = ""
    private var latestOldApkSha256 = ""
    private var latestTargetApkSha256 = ""
    private var latestPatchFromCode = -1L
    private var latestPatchToCode = -1L
    private var downloadId = -1L''',
    '''    private var latestApkUrl = ""
    private var latestApkUrls: List<String> = emptyList()
    private var latestPatchUrl = ""
    private var latestPatchUrls: List<String> = emptyList()
    private var latestPatchSha256 = ""
    private var latestOldApkSha256 = ""
    private var latestTargetApkSha256 = ""
    private var latestPatchFromCode = -1L
    private var latestPatchToCode = -1L
    private var fullApkDownloadQueue: List<String> = emptyList()
    private var fullApkSourceIndex = 0
    private var downloadId = -1L''',
    "update state fields"
)

old_download_success = '''                            manager.getUriForDownloadedFile(id)?.let { uri ->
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
                            }'''
new_download_success = '''                            manager.getUriForDownloadedFile(id)?.let { uri ->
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
                                        manager.remove(id)
                                        logException("Full APK verification failed; trying the next trusted source", e)
                                        runOnUiThread {
                                            if (!startNextFullApkDownload()) {
                                                updateButton.isEnabled = true
                                                updateProgress.visibility = View.GONE
                                                updateStatus.text = "完整安装包校验失败，所有可信下载源均已尝试。"
                                            } else {
                                                updateStatus.text = "当前下载源校验失败，正在切换备用源…"
                                            }
                                        }
                                    }
                                }
                            } ?: run {
                                if (!startNextFullApkDownload()) {
                                    updateButton.isEnabled = true
                                    updateProgress.visibility = View.GONE
                                    updateStatus.text = "无法读取下载文件，所有可信下载源均已尝试。"
                                }
                            }'''
source = replace_once(source, old_download_success, new_download_success, "full APK verification fallback")

old_failed = '''                        DownloadManager.STATUS_FAILED -> {
                            downloadId = -1L
                            updateProgress.visibility = View.GONE
                            updateStatus.text = "下载失败，请检查网络后重试。"
                            return
                        }'''
new_failed = '''                        DownloadManager.STATUS_FAILED -> {
                            manager.remove(downloadId)
                            downloadId = -1L
                            if (!startNextFullApkDownload()) {
                                updateProgress.visibility = View.GONE
                                updateButton.isEnabled = true
                                updateStatus.text = "所有可信 APK 下载源均失败，请检查网络后重试。"
                            }
                            return
                        }'''
source = replace_once(source, old_failed, new_failed, "full APK download failure fallback")

old_fetch = '''                val connection = (URL("https://raw.githubusercontent.com/shonzy114514/MP4-to-MP3-Releases/main/latest.json")
                    .openConnection() as HttpURLConnection).apply {
                    connectTimeout = 10000
                    readTimeout = 10000
                    requestMethod = "GET"
                    setRequestProperty("Cache-Control", "no-cache")
                }
                val body = try {
                    if (connection.responseCode != HttpURLConnection.HTTP_OK) error("服务器返回 HTTP ${connection.responseCode}")
                    connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                } finally { connection.disconnect() }
                val json = JSONObject(body)'''
source = replace_once(source, old_fetch, '''                val json = fetchLatestUpdateManifest()''', "manifest fetch replacement")

old_apk = '''                val apk = json.getString("apkUrl")
                require(apk.startsWith("https://github.com/")) { "下载地址必须是 GitHub HTTPS 地址" }'''
new_apk = '''                val config = loadUpdateSourceConfig()
                val apkUrls = parseTrustedArtifactUrls(json.optJSONArray("apkUrls"), json.optString("apkUrl", ""), config)
                require(apkUrls.isNotEmpty()) { "没有可信的 HTTPS APK 下载地址，已阻止更新" }
                val apk = apkUrls.first()
                latestApkUrls = apkUrls'''
source = replace_once(source, old_apk, new_apk, "APK mirror parsing")

old_reset = '''                latestPatchUrl = ""
                latestPatchSha256 = ""'''
source = replace_once(source, old_reset, '''                latestPatchUrl = ""
                latestPatchUrls = emptyList()
                latestPatchSha256 = ""''', "patch URL reset")

old_patch = '''                    val patchUrl = patch.optString("patchUrl", "")
                    val patchHash = patch.optString("patchSha256", "")
                    val oldHash = patch.optString("oldApkSha256", "")
                    val targetHash = patch.optString("targetApkSha256", "")
                    if (from == current && to == remoteCode && patchUrl.startsWith("https://github.com/") &&
                        patchHash.matches(Regex("(?i)[0-9a-f]{64}")) && oldHash.matches(Regex("(?i)[0-9a-f]{64}")) &&
                        targetHash.matches(Regex("(?i)[0-9a-f]{64}"))) {
                        latestPatchUrl = patchUrl'''
new_patch = '''                    val patchUrl = patch.optString("patchUrl", "")
                    val patchUrls = parseTrustedArtifactUrls(patch.optJSONArray("patchUrls"), patchUrl, config)
                    val patchHash = patch.optString("patchSha256", "")
                    val oldHash = patch.optString("oldApkSha256", "")
                    val targetHash = patch.optString("targetApkSha256", "")
                    if (from == current && to == remoteCode && patchUrls.isNotEmpty() &&
                        patchHash.matches(Regex("(?i)[0-9a-f]{64}")) && oldHash.matches(Regex("(?i)[0-9a-f]{64}")) &&
                        targetHash.matches(Regex("(?i)[0-9a-f]{64}"))) {
                        latestPatchUrls = patchUrls
                        latestPatchUrl = patchUrls.first()'''
source = replace_once(source, old_patch, new_patch, "patch mirror parsing")

source = replace_once(
    source,
    'downloadToFile(latestPatchUrl, patchFile) { done, total -> runOnUiThread {',
    'downloadToVerifiedFile(latestPatchUrls.ifEmpty { listOf(latestPatchUrl) }, patchFile, latestPatchSha256) { done, total -> runOnUiThread {',
    "verified patch mirror download"
)

helper = '''    private fun loadUpdateSourceConfig(): JSONObject {
        return try {
            assets.open("update-sources.json").bufferedReader(Charsets.UTF_8).use { JSONObject(it.readText()) }
        } catch (e: Exception) {
            logException("Update source config unavailable; using GitHub fallback", e)
            JSONObject()
                .put("domesticManifestUrl", "")
                .put("githubManifestUrl", "https://raw.githubusercontent.com/shonzy114514/MP4-to-MP3-Releases/main/latest.json")
                .put("allowedArtifactHosts", org.json.JSONArray())
        }
    }

    private fun isTrustedUpdateUrl(value: String, config: JSONObject): Boolean {
        val uri = Uri.parse(value)
        if (!uri.scheme.equals("https", ignoreCase = true)) return false
        if (!uri.userInfo.isNullOrBlank()) return false
        if (uri.port != -1 && uri.port != 443) return false
        val host = uri.host?.lowercase(java.util.Locale.US) ?: return false
        val allowed = mutableSetOf("github.com", "raw.githubusercontent.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com")
        val domesticUri = Uri.parse(config.optString("domesticManifestUrl", ""))
        val domesticHost = if (
            domesticUri.scheme.equals("https", ignoreCase = true) &&
            (domesticUri.port == -1 || domesticUri.port == 443)
        ) domesticUri.host?.lowercase(java.util.Locale.US) else null
        if (!domesticHost.isNullOrBlank()) allowed.add(domesticHost)
        val artifactHosts = config.optJSONArray("allowedArtifactHosts")
        if (artifactHosts != null) {
            for (i in 0 until artifactHosts.length()) {
                val candidate = artifactHosts.optString(i, "").trim().lowercase(java.util.Locale.US)
                if (candidate.isNotBlank()) allowed.add(candidate)
            }
        }
        return host in allowed
    }

    private fun parseTrustedArtifactUrls(
        mirrors: org.json.JSONArray?,
        primary: String,
        config: JSONObject
    ): List<String> {
        val values = mutableListOf<String>()
        if (mirrors != null) {
            for (i in 0 until mirrors.length()) {
                val candidate = mirrors.optString(i, "")
                if (candidate.isNotBlank()) values.add(candidate)
            }
        }
        if (primary.isNotBlank()) values.add(primary)
        return values.distinct().filter { isTrustedUpdateUrl(it, config) }
    }

    private fun fetchLatestUpdateManifest(): JSONObject {
        val config = loadUpdateSourceConfig()
        val defaultGithub = "https://raw.githubusercontent.com/shonzy114514/MP4-to-MP3-Releases/main/latest.json"
        val domestic = config.optString("domesticManifestUrl", "")
        val github = config.optString("githubManifestUrl", "").ifBlank { defaultGithub }
        val sources = listOf(domestic, github, defaultGithub)
            .filter { it.isNotBlank() && isTrustedUpdateUrl(it, config) }
            .distinct()
        val valid = mutableListOf<JSONObject>()
        val failures = mutableListOf<String>()
        for (url in sources) {
            for (attempt in 1..2) {
                var connection: HttpURLConnection? = null
                try {
                    connection = (URL(url).openConnection() as HttpURLConnection).apply {
                        connectTimeout = 15000
                        readTimeout = 20000
                        requestMethod = "GET"
                        instanceFollowRedirects = true
                        setRequestProperty("Cache-Control", "no-cache")
                    }
                    val responseCode = connection.responseCode
                    require(responseCode == HttpURLConnection.HTTP_OK) {
                        "更新清单服务器返回 HTTP " + responseCode
                    }
                    require(isTrustedUpdateUrl(connection.url.toString(), config)) { "更新清单重定向到了未授权主机" }
                    val body = connection.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
                    val candidate = JSONObject(body)
                    require(candidate.optLong("versionCode", -1L) >= 0L) { "更新清单缺少有效 versionCode" }
                    require(candidate.optString("versionName").isNotBlank()) { "更新清单缺少 versionName" }
                    require(parseTrustedArtifactUrls(
                        candidate.optJSONArray("apkUrls"),
                        candidate.optString("apkUrl", ""),
                        config
                    ).isNotEmpty()) { "更新清单没有可信 APK 下载地址" }
                    require(candidate.optString("apkSha256", "").matches(Regex("(?i)[0-9a-f]{64}"))) {
                        "更新清单缺少有效 APK SHA-256"
                    }
                    valid.add(candidate)
                    break
                } catch (e: Exception) {
                    failures.add((Uri.parse(url).host ?: "trusted host") + " 第 " + attempt + " 次：" + (e.localizedMessage ?: "网络错误"))
                    logException("Update manifest source failed: " + url, e)
                } finally {
                    connection?.disconnect()
                }
            }
        }
        if (valid.isEmpty()) error("所有可信更新清单源均不可用或内容无效：" + failures.joinToString("；"))
        return valid.maxByOrNull { it.optLong("versionCode", -1L) }!!
    }

'''
source = replace_once(
    source,
    '    private fun checkForUpdates() {',
    helper + '''    private fun checkForUpdates() {
        // Keep network/VPN guidance visible without replacing live update status text.
        val updateParent = updateStatus.parent as? android.view.ViewGroup
        if (updateParent != null && updateParent.findViewWithTag<android.view.View>("update-network-guidance") == null) {
            val hint = android.widget.TextView(this).apply {
                tag = "update-network-guidance"
                text = "网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。若下载失败或速度异常，可尝试切换网络，或调整 VPN/代理设置后重试；关闭 VPN 并不保证一定能解决问题。"
                textSize = 12f
                setTextColor(android.graphics.Color.GRAY)
                setPadding(0, 8, 0, 8)
            }
            updateParent.addView(hint)
        }
''',
    "manifest resolver helper insertion"
)

start = source.index("    private fun downloadFullApkUpdate() {")
end = source.index("    private fun downloadToFile(", start)
new_download_methods = '''    private fun downloadFullApkUpdate() {
        val urls = latestApkUrls.ifEmpty { listOf(latestApkUrl).filter { it.isNotBlank() } }
        fullApkDownloadQueue = urls.flatMap { listOf(it, it) }
        fullApkSourceIndex = 0
        updateButton.isEnabled = false
        if (!startNextFullApkDownload()) {
            updateButton.isEnabled = true
            updateProgress.visibility = View.GONE
            updateStatus.text = "没有可用的可信 APK 下载源。"
        }
    }

    private fun startNextFullApkDownload(): Boolean {
        if (fullApkSourceIndex >= fullApkDownloadQueue.size) return false
        val url = fullApkDownloadQueue[fullApkSourceIndex]
        fullApkSourceIndex += 1
        try {
            val request = DownloadManager.Request(Uri.parse(url)).apply {
                setTitle("视频音频提取器 更新")
                setDescription("正在下载版本 " + latestVersionName)
                setMimeType("application/vnd.android.package-archive")
                setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                setDestinationInExternalFilesDir(
                    this@MainActivity,
                    Environment.DIRECTORY_DOWNLOADS,
                    "MP4-to-MP3-" + latestVersionName + "-source" + fullApkSourceIndex + ".apk"
                )
            }
            downloadId = (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(request)
            updateProgress.visibility = View.VISIBLE
            updateProgress.isIndeterminate = true
            updateStatus.text = "正在尝试更新源 " + fullApkSourceIndex + "/" + fullApkDownloadQueue.size + "…"
            mainHandler.removeCallbacks(downloadPoll)
            mainHandler.post(downloadPoll)
            logLine("Update download started from " + (Uri.parse(url).host ?: "trusted host"))
            return true
        } catch (e: Exception) {
            logException("Start full APK download source failed", e)
            return startNextFullApkDownload()
        }
    }

    private fun downloadToVerifiedFile(
        urls: List<String>,
        destination: File,
        expectedHash: String,
        onProgress: (Long, Long) -> Unit
    ) {
        require(expectedHash.matches(Regex("(?i)[0-9a-f]{64}"))) { "差分补丁缺少有效 SHA-256" }
        val failures = mutableListOf<String>()
        for (url in urls.distinct()) {
            for (attempt in 1..2) {
                try {
                    destination.delete()
                    downloadToFile(url, destination, onProgress)
                    require(sha256(destination).equals(expectedHash, ignoreCase = true)) {
                        "差分补丁 SHA-256 校验失败"
                    }
                    return
                } catch (e: Exception) {
                    destination.delete()
                    failures.add((Uri.parse(url).host ?: "trusted host") + " 第 " + attempt + " 次：" + (e.localizedMessage ?: "下载失败"))
                    logException("Patch download source failed: " + url, e)
                }
            }
        }
        error("所有可信差分补丁源均失败或校验未通过：" + failures.joinToString("；"))
    }

'''
source = source[:start] + new_download_methods + source[end:]

source = source.replace(
    '            readTimeout = 30000',
    '            readTimeout = 60000',
    1
)

old_download_method = '''    private fun downloadToFile(url: String, destination: File, onProgress: (Long, Long) -> Unit) {
        val connection = (URL(url).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15000
            readTimeout = 60000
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
    }'''
new_download_method = '''    private fun downloadToFile(url: String, destination: File, onProgress: (Long, Long) -> Unit) {
        val config = loadUpdateSourceConfig()
        var currentUrl = URL(url)
        var redirects = 0
        var connection: HttpURLConnection? = null
        try {
            while (true) {
                require(isTrustedUpdateUrl(currentUrl.toString(), config)) { "补丁下载地址或重定向目标不受信任" }
                val activeConnection = currentUrl.openConnection() as HttpURLConnection
                connection = activeConnection
                activeConnection.apply {
                    connectTimeout = 15000
                    readTimeout = 60000
                    requestMethod = "GET"
                    instanceFollowRedirects = false
                }
                val responseCode = activeConnection.responseCode
                if (responseCode in 300..399) {
                    val location = activeConnection.getHeaderField("Location") ?: error("补丁服务器返回重定向但缺少 Location")
                    val nextUrl = URL(currentUrl, location)
                    activeConnection.disconnect()
                    connection = null
                    redirects += 1
                    require(redirects <= 5) { "补丁下载重定向次数过多" }
                    require(isTrustedUpdateUrl(nextUrl.toString(), config)) { "补丁下载重定向到了不受信任的主机" }
                    currentUrl = nextUrl
                    continue
                }
                require(responseCode == HttpURLConnection.HTTP_OK) { "补丁服务器返回 HTTP $responseCode" }
                val total = activeConnection.contentLengthLong
                activeConnection.inputStream.buffered().use { input ->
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
                return
            }
        } finally {
            connection?.disconnect()
        }
    }'''
source = replace_once(source, old_download_method, new_download_method, "trusted patch redirect handling")
main.write_text(source, encoding="utf-8")

assets = root / "app/src/main/assets"
assets.mkdir(parents=True, exist_ok=True)

# Translate the shared web/release registry into the Android client's flat schema.
# Keep this generated file in sync with update-sources.json; never invent a mirror.
registry_path = Path(__file__).resolve().parent.parent / "update-sources.json"
registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.is_file() else {}
domestic = registry.get("domestic") if isinstance(registry.get("domestic"), dict) else {}
github = registry.get("github") if isinstance(registry.get("github"), dict) else {}
artifact_hosts = registry.get("allowedArtifactHosts", [])
host_pattern = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$")
if not isinstance(artifact_hosts, list) or any(
    not isinstance(host, str) or not host_pattern.fullmatch(host.strip())
    for host in artifact_hosts
):
    raise SystemExit("update-sources.json: allowedArtifactHosts must contain valid host names without ports or paths")

config = {
    "domesticManifestUrl": domestic.get("androidManifestUrl", "") or "",
    "githubManifestUrl": github.get("androidManifestUrl", "") or
        "https://raw.githubusercontent.com/shonzy114514/MP4-to-MP3-Releases/main/latest.json",
    "allowedArtifactHosts": artifact_hosts
}
for key in ("domesticManifestUrl", "githubManifestUrl"):
    value = config[key]
    if value and not value.startswith("https://"):
        raise SystemExit(f"update-sources.json: {key} must use HTTPS")
(assets / "update-sources.json").write_text(
    json.dumps(config, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

print("Applied Android 1.6 domestic-first update source overlay.")
print(f"Domestic manifest configured: {bool(config['domesticManifestUrl'])}")
print("Only GitHub and explicitly configured HTTPS hosts are trusted.")
