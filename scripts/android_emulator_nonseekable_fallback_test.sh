#!/usr/bin/env bash
set -euo pipefail

FIXTURE="${ANDROID_MP3_FIXTURE:-android-mp3-audio-track-fixture.mp4}"
test -s "$FIXTURE"
DEBUG_ROOT="project/app/src/debug"
PKG="com.shonzy.mp3converter"
JAVA_ROOT="$DEBUG_ROOT/java/com/shonzy/mp3converter"
mkdir -p "$DEBUG_ROOT/assets" "$JAVA_ROOT"
cp "$FIXTURE" "$DEBUG_ROOT/assets/nonseekable.mp4"

cat > "$DEBUG_ROOT/AndroidManifest.xml" <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <application>
    <provider
      android:name=".NonSeekableFixtureProvider"
      android:authorities="com.shonzy.mp3converter.nonseekable"
      android:exported="false"
      android:grantUriPermissions="true" />
    <activity
      android:name=".NonSeekableFallbackTestActivity"
      android:exported="true"
      android:theme="@android:style/Theme.Material.Light.NoActionBar" />
  </application>
</manifest>
XML

cat > "$JAVA_ROOT/NonSeekableFixtureProvider.kt" <<'KOTLIN'
package com.shonzy.mp3converter

import android.content.ContentProvider
import android.content.ContentValues
import android.database.Cursor
import android.net.Uri
import android.os.ParcelFileDescriptor
import java.io.FileNotFoundException
import kotlin.concurrent.thread

class NonSeekableFixtureProvider : ContentProvider() {
    override fun onCreate() = true
    override fun getType(uri: Uri) = "video/mp4"
    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor? = null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = null
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?) = 0
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?) = 0

    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor {
        if (uri.lastPathSegment != "fixture.mp4" || mode != "r") throw FileNotFoundException(uri.toString())
        val app = context ?: throw FileNotFoundException("Provider context unavailable")
        val (readEnd, writeEnd) = ParcelFileDescriptor.createPipe()
        thread(name = "nonseekable-fixture-writer") {
            ParcelFileDescriptor.AutoCloseOutputStream(writeEnd).use { output ->
                app.assets.open("nonseekable.mp4").use { input -> input.copyTo(output, 64 * 1024) }
            }
        }
        return readEnd
    }
}
KOTLIN

cat > "$JAVA_ROOT/NonSeekableFallbackTestActivity.kt" <<'KOTLIN'
package com.shonzy.mp3converter

import android.app.Activity
import android.os.Bundle
import android.util.Log
import android.net.Uri
import java.io.File

class NonSeekableFallbackTestActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Thread({
            val tag = "VAE_NONSEEKABLE_TEST"
            var staged: File? = null
            val output = File(filesDir, "nonseekable-fallback.mp3")
            try {
                Log.i(tag, "START: activity entered regression test")
                val engine = VaeEngine(this)
                val uri = Uri.parse("content://com.shonzy.mp3converter.nonseekable/fixture.mp4")
                check(engine.probe(uri) == null) { "Pipe-backed provider was unexpectedly considered seekable." }
                Log.i(tag, "PASS: provider URI correctly detected as non-seekable")
                staged = File.createTempFile("nonseekable-", ".mp4", cacheDir)
                contentResolver.openInputStream(uri).use { input ->
                    checkNotNull(input) { "Provider returned no input stream." }
                    val copied = VaeEngine.stageSequentialInput(input, staged!!, {}, { false })
                    check(copied > 128L) { "Staged provider content is unexpectedly small." }
                    Log.i(tag, "PASS: sequential provider stream staged bytes=$copied")
                }
                val probe = engine.probe(staged!!)
                check(probe.mime.equals("audio/mpeg", true)) { "Staged file audio MIME was ${probe.mime}" }
                val plan = engine.plan(probe, 0L, null)
                check(plan.decision.mode == VaeEnginePlanner.Mode.DIRECT_MP3_COPY) { "Unexpected plan ${plan.decision.mode}" }
                engine.execute(plan, output, {}, { false }, {}) { _, _, _, _ ->
                    error("Direct MP3 fixture must not invoke decoder.")
                }
                val validation = engine.validate(output, plan.decision.expectedDurationUs)
                check(validation.bytes > 128L) { "Validated output too small." }
                Log.i(tag, "PASS: fallback staged file probed, planned, executed and validated; bytes=${validation.bytes}; durationUs=${validation.durationUs}")
            } catch (error: Throwable) {
                Log.e(tag, "FAIL: non-seekable fallback regression", error)
            } finally {
                staged?.delete()
                runOnUiThread { finish() }
            }
        }, "vae-nonseekable-regression").start()
    }
}
KOTLIN

(cd project && gradle --no-daemon --stacktrace :app:assembleDebug)
APK="project/app/build/outputs/apk/debug/app-debug.apk"
test -s "$APK"
adb install -r "$APK"
adb logcat -c
adb shell am start -n "$PKG/.NonSeekableFallbackTestActivity"
PASS=0
for attempt in $(seq 1 45); do
  LOGS="$(adb logcat -d | grep 'VAE_NONSEEKABLE_TEST' || true)"
  if printf '%s\n' "$LOGS" | grep -q 'PASS: fallback staged file probed, planned, executed and validated'; then PASS=1; break; fi
  if printf '%s\n' "$LOGS" | grep -q 'FAIL: non-seekable fallback regression'; then printf '%s\n' "$LOGS"; exit 1; fi
  sleep 1
done
[ "$PASS" -eq 1 ] || { adb logcat -d -s VAE_NONSEEKABLE_TEST:I VAE_NONSEEKABLE_TEST:E; echo "Non-seekable provider regression did not complete." >&2; exit 1; }
adb exec-out run-as "$PKG" cat files/nonseekable-fallback.mp3 > /tmp/android-nonseekable-fallback.mp3
test -s /tmp/android-nonseekable-fallback.mp3
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 /tmp/android-nonseekable-fallback.mp3 | grep -qx mp3
adb shell am force-stop "$PKG"
adb uninstall "$PKG" >/dev/null
echo "PASS: real pipe-backed ContentProvider fallback completed end-to-end on Android emulator."
