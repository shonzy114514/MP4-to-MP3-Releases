#!/usr/bin/env bash
set -euo pipefail

APK="${APK_PATH:-project/app/build/outputs/apk/debug/app-debug.apk}"
FIXTURE="${ANDROID_MP3_FIXTURE:-android-stream-copy-fixture.mp3}"
FIXTURE_NAME="android-stream-copy-fixture.mp3"
REMOTE_DIR="/sdcard/Download"
REMOTE_FIXTURE="$REMOTE_DIR/$FIXTURE_NAME"
REMOTE_OUTPUT="/sdcard/Download/MP4转MP3/android-stream-copy-fixture.mp3"
ADB_BIN="$(command -v adb)"
adb() { timeout 10s "$ADB_BIN" "$@"; }

dump_ui() {
  local remote="$1"
  local local_path="$2"
  for attempt in $(seq 1 5); do
    adb shell uiautomator dump "$remote" >/tmp/android-mp3-uiautomator.log 2>&1 || true
    if adb pull "$remote" "$local_path" >/dev/null 2>&1 && grep -q '<hierarchy' "$local_path"; then return 0; fi
    sleep 2
  done
  cat /tmp/android-mp3-uiautomator.log || true
  adb logcat -d -t 250 | tail -n 150 || true
  return 1
}

tap_target() {
  local xml="$1" selector="$2" index="$3" coords
  coords="$(python3 scripts/android_emulator_ui_tap.py "$xml" "$selector" "$index")"
  adb shell input tap $coords
}

longpress_target() {
  local xml="$1" selector="$2" index="$3" coords x y
  coords="$(python3 scripts/android_emulator_ui_tap.py "$xml" "$selector" "$index")"
  read -r x y <<< "$coords"
  adb shell input swipe "$x" "$y" "$x" "$y" 1000
}

if [ ! -s "$APK" ]; then echo "Missing Android APK: $APK" >&2; exit 1; fi
if [ ! -s "$FIXTURE" ]; then echo "Missing MP3 stream-copy fixture: $FIXTURE" >&2; exit 1; fi
timeout 90s "$ADB_BIN" install -r "$APK"
adb wait-for-device
for attempt in $(seq 1 30); do
  if [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; then break; fi
  sleep 2
done
[ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ] || { echo "Android emulator did not finish booting." >&2; exit 1; }

adb shell mkdir -p "$REMOTE_DIR" "/sdcard/Download/MP4转MP3"
adb shell rm -f "$REMOTE_OUTPUT"
adb push "$FIXTURE" "$REMOTE_FIXTURE"
adb shell test -s "$REMOTE_FIXTURE"
adb logcat -c
adb shell monkey -p com.shonzy.mp3converter 1 >/dev/null
sleep 5
dump_ui /sdcard/mp3-copy-launch.xml /tmp/mp3-copy-launch.xml
if ! adb shell pidof com.shonzy.mp3converter >/dev/null; then
  adb logcat -d -s AndroidRuntime:E
  echo "Android app did not remain alive after launch." >&2
  exit 1
fi

# The direct-copy path requires an untrimmed MP3. Verify the default start/end
# controls before opening the SAF picker.
dump_ui /sdcard/mp3-copy-settings.xml /tmp/mp3-copy-settings.xml
grep -q '00:00:00' /tmp/mp3-copy-settings.xml
tap_target /tmp/mp3-copy-settings.xml button 0
sleep 3
dump_ui /sdcard/mp3-copy-picker.xml /tmp/mp3-copy-picker.xml

if grep -Fq "$FIXTURE_NAME" /tmp/mp3-copy-picker.xml; then
  cp /tmp/mp3-copy-picker.xml /tmp/mp3-copy-file.xml
else
  if grep -qi "Show roots\\|content-desc=\\"Show roots\\"" /tmp/mp3-copy-picker.xml; then
    tap_target /tmp/mp3-copy-picker.xml roots 0
    sleep 2
    dump_ui /sdcard/mp3-copy-roots.xml /tmp/mp3-copy-roots.xml
  else
    cp /tmp/mp3-copy-picker.xml /tmp/mp3-copy-roots.xml
  fi
  if grep -q 'sdk_gphone64_x86_64' /tmp/mp3-copy-roots.xml; then
    tap_target /tmp/mp3-copy-roots.xml storage 0
    sleep 3
    dump_ui /sdcard/mp3-copy-storage.xml /tmp/mp3-copy-storage.xml
    if ! grep -qi 'Download' /tmp/mp3-copy-storage.xml; then
      tap_target /tmp/mp3-copy-storage.xml listview 0
      sleep 2
      dump_ui /sdcard/mp3-copy-storage-list.xml /tmp/mp3-copy-storage.xml
    fi
    for attempt in $(seq 1 8); do
      grep -qi 'Download' /tmp/mp3-copy-storage.xml && break
      adb shell input swipe 540 1500 540 650 450
      sleep 1
      dump_ui /sdcard/mp3-copy-storage-scroll.xml /tmp/mp3-copy-storage.xml
    done
    grep -qi 'Download' /tmp/mp3-copy-storage.xml || { cat /tmp/mp3-copy-storage.xml; exit 1; }
    tap_target /tmp/mp3-copy-storage.xml downloads 0
  else
    tap_target /tmp/mp3-copy-roots.xml downloads 0
  fi
  sleep 3
  dump_ui /sdcard/mp3-copy-files.xml /tmp/mp3-copy-file.xml
fi

longpress_target /tmp/mp3-copy-file.xml "fixture:$FIXTURE_NAME" 0
sleep 2
dump_ui /sdcard/mp3-copy-selected.xml /tmp/mp3-copy-selected.xml
if grep -q 'package="com.google.android.apps.photos"' /tmp/mp3-copy-selected.xml; then
  echo "SAF picker opened Photos instead of selecting the MP3 fixture." >&2
  cat /tmp/mp3-copy-selected.xml
  exit 1
fi
tap_target /tmp/mp3-copy-selected.xml confirm 0

for attempt in $(seq 1 45); do
  if adb shell test -s "$REMOTE_OUTPUT"; then break; fi
  sleep 1
done
if ! adb shell test -s "$REMOTE_OUTPUT"; then
  dump_ui /sdcard/mp3-copy-result.xml /tmp/mp3-copy-result.xml || true
  adb shell ls -la "/sdcard/Download/MP4转MP3" || true
  adb logcat -d -t 400 | tail -n 200 || true
  echo "Android MP3 stream-copy output was not created." >&2
  exit 1
fi
adb pull "$REMOTE_OUTPUT" /tmp/android-stream-copy-output.mp3
test -s /tmp/android-stream-copy-output.mp3

vae_logs="$(adb logcat -d -s MP4toMP3:D)"
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE source=content-uri'; then
  echo "Expected MP3 stream-copy to read the seekable SAF URI directly." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE plan=DIRECT_MP3_COPY'; then
  echo "Expected untrimmed MP3 input to use the direct MP3 sample-copy plan." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE validation passed'; then
  echo "Expected direct-copy output validation to pass." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi

duration="$(ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/android-stream-copy-output.mp3)"
python3 -c "d=float('$duration'); assert 4.5 <= d <= 5.5, f'Expected ~5s direct-copy output, got {d:.3f}s'; print(f'PASS: Android VAE direct MP3 stream-copy produced a valid {d:.2f}s MP3.')"
if adb logcat -d -s AndroidRuntime:E | grep -q 'FATAL EXCEPTION'; then
  adb logcat -d -s AndroidRuntime:E
  exit 1
fi
adb shell am force-stop com.shonzy.mp3converter
adb uninstall com.shonzy.mp3converter >/dev/null
