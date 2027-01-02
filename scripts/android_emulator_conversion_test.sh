#!/usr/bin/env bash
set -euo pipefail

APK="${APK_PATH:-project/app/build/outputs/apk/debug/app-debug.apk}"
SKIP_APK_INSTALL="${SKIP_APK_INSTALL:-false}"
APP_VERSION_LABEL="${APP_VERSION_LABEL:-Android debug APK}"
FIXTURE="${ANDROID_CLIP_FIXTURE:-android-clip-fixture.mp4}"
FIXTURE_NAME="$(basename "$FIXTURE")"
OUTPUT_NAME="${FIXTURE_NAME%.*}.mp3"
REMOTE_DIR="/sdcard/Movies"
REMOTE_FIXTURE="$REMOTE_DIR/$FIXTURE_NAME"
ADB_BIN="$(command -v adb)"
adb() {
  timeout 8s "$ADB_BIN" "$@"
}

dump_ui() {
  local remote_path="$1"
  local local_path="$2"
  for attempt in $(seq 1 5); do
    echo "Capturing Android UI hierarchy ($attempt/5): $remote_path"
    adb shell uiautomator dump "$remote_path" >/tmp/uiautomator-dump.log 2>&1 || true
    if adb pull "$remote_path" "$local_path" >/dev/null 2>&1 && grep -q '<hierarchy' "$local_path"; then
      echo "PASS: captured $remote_path"
      return 0
    fi
    sleep 2
  done
  cat /tmp/uiautomator-dump.log || true
  echo "Unable to capture Android UI hierarchy: $remote_path" >&2
  adb shell dumpsys activity activities | tail -n 100 || true
  adb logcat -d -t 500 | tail -n 250 || true
  return 1
}

tap_target() {
  local xml="$1"
  local selector="$2"
  local index="$3"
  local coords
  coords="$(python3 scripts/android_emulator_ui_tap.py "$xml" "$selector" "$index")"
  adb shell input tap $coords
}

longpress_target() {
  local xml="$1"
  local selector="$2"
  local index="$3"
  local coords
  coords="$(python3 scripts/android_emulator_ui_tap.py "$xml" "$selector" "$index")"
  read -r x y <<< "$coords"
  adb shell input swipe "$x" "$y" "$x" "$y" 1000
}

if [ "$SKIP_APK_INSTALL" = "true" ]; then
  echo "Using the already installed and updated APK: $APK"
else
  timeout 90s "$ADB_BIN" install "$APK"
fi
ADB_READY=0
for attempt in $(seq 1 6); do
  if timeout 8s adb wait-for-device; then
    ADB_READY=1
    break
  fi
  echo "ADB is not ready; restarting the daemon ($attempt/6)." >&2
  adb kill-server >/dev/null 2>&1 || true
  adb start-server >/dev/null 2>&1 || true
  sleep 2
done
[ "$ADB_READY" -eq 1 ] || { echo "ADB did not connect to the Android emulator." >&2; exit 1; }
BOOT_READY=0
for attempt in $(seq 1 30); do
  if [ "$(timeout 5s adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ]; then
    BOOT_READY=1
    break
  fi
  sleep 2
done
if [ "$BOOT_READY" -ne 1 ]; then
  adb devices -l || true
  adb logcat -d -t 300 | tail -n 150 || true
  echo "Android emulator storage did not finish booting." >&2
  exit 1
fi

push_fixture_to() {
  local directory="$1"
  local target="$directory/$FIXTURE_NAME"
  for attempt in $(seq 1 5); do
    if ! timeout 8s adb wait-for-device; then
      adb kill-server >/dev/null 2>&1 || true
      adb start-server >/dev/null 2>&1 || true
      sleep 2
      continue
    fi
    if adb shell mkdir -p "$directory" >/dev/null 2>&1 &&
       adb push "$FIXTURE" "$directory/" &&
       adb shell test -s "$target"; then
      REMOTE_DIR="$directory"
      REMOTE_FIXTURE="$target"
      return 0
    fi
    echo "Retrying fixture copy to $directory ($attempt/5)." >&2
    sleep 2
  done
  return 1
}

# Use the standard Downloads directory: Android 15's SAF picker exposes it
# consistently, while Movies may be hidden from the visible internal-storage list.
if ! push_fixture_to /sdcard/Download; then
  echo "Downloads storage was not writable; falling back to Android Movies."
  push_fixture_to /sdcard/Movies
fi
adb shell ls -l "$REMOTE_FIXTURE"
adb logcat -c
# Avoid kicking off a full media-library scan on the API 28 emulator; the Storage Access Framework can browse Movies directly.
adb shell monkey -p com.shonzy.mp3converter 1
sleep 5
# The hosted Android 15 emulator can stall Pixel Launcher during first boot.
# Recover the system ANR dialog before judging the app's own startup state.
dump_ui /sdcard/launch-ui.xml /tmp/launch-ui.xml
if grep -qi "Pixel Launcher isn't responding" /tmp/launch-ui.xml; then
  echo "Recovering the Android emulator launcher ANR (not an app crash)."
  tap_target /tmp/launch-ui.xml wait 0
  sleep 8
  adb shell monkey -p com.shonzy.mp3converter 1
  sleep 5
fi
if ! adb shell pidof com.shonzy.mp3converter >/dev/null; then
  adb logcat -d -s AndroidRuntime:E
  echo "Android app process did not remain alive after launch." >&2
  exit 1
fi

CLIP_CONTROLS_READY=0
for attempt in $(seq 1 4); do
  dump_ui /sdcard/clip-settings-ui.xml /tmp/clip-settings-ui.xml
  EDIT_COUNT="$( (grep -o 'class="android.widget.EditText"' /tmp/clip-settings-ui.xml || true) | wc -l | tr -d ' ')"
  if [ "$EDIT_COUNT" -ge 2 ]; then
    CLIP_CONTROLS_READY=1
    break
  fi
  sleep 2
done
if [ "$CLIP_CONTROLS_READY" -ne 1 ]; then
  cat /tmp/clip-settings-ui.xml
  adb shell dumpsys activity activities | tail -n 100 || true
  adb logcat -d -t 500 | tail -n 250 || true
  echo "Android clip start/end controls did not appear; EditText count=$EDIT_COUNT." >&2
  exit 1
fi
python3 -c "import xml.etree.ElementTree as E; r=E.parse('/tmp/clip-settings-ui.xml').getroot(); n=[x for x in r.iter('node') if 'edittext' in x.attrib.get('class','').lower()]; assert len(n)>=2, 'Expected two clip time inputs'; print('PASS: Android clip start/end controls are visible.')"
tap_target /tmp/clip-settings-ui.xml edit 0
adb shell input keyevent 123
for _ in 1 2 3 4 5 6 7 8; do adb shell input keyevent 67; done
adb shell input text 00:00:01
tap_target /tmp/clip-settings-ui.xml edit 1
adb shell input text 00:00:03
adb shell input keyevent 4
sleep 3
dump_ui /sdcard/clip-ready-ui.xml /tmp/clip-ready-ui.xml
grep -q '00:00:01' /tmp/clip-ready-ui.xml
grep -q '00:00:03' /tmp/clip-ready-ui.xml
tap_target /tmp/clip-ready-ui.xml button 0
sleep 4
dump_ui /sdcard/picker-ui.xml /tmp/picker-ui.xml

if grep -Fq "$FIXTURE_NAME" /tmp/picker-ui.xml; then
  cp /tmp/picker-ui.xml /tmp/picker-movies-ui.xml
else
  # On Android 15 the SAF picker opens in Recent and hides Movies behind Show roots.
  if grep -qi "Show roots\|content-desc=\"Show roots\"" /tmp/picker-ui.xml; then
    tap_target /tmp/picker-ui.xml roots 0
    sleep 2
    dump_ui /sdcard/picker-roots-ui.xml /tmp/picker-roots-ui.xml
  else
    cp /tmp/picker-ui.xml /tmp/picker-roots-ui.xml
  fi
  # Android 15 exposes internal storage as the emulator device name.
  # Navigate to the same folder used by fixture staging (Movies or Downloads).
  if grep -q 'sdk_gphone64_x86_64' /tmp/picker-roots-ui.xml; then
    tap_target /tmp/picker-roots-ui.xml storage 0
    sleep 3
    dump_ui /sdcard/picker-storage-ui.xml /tmp/picker-storage-ui.xml
    if [ "$REMOTE_DIR" = "/sdcard/Movies" ]; then
      if ! grep -qi 'Movies' /tmp/picker-storage-ui.xml; then
        tap_target /tmp/picker-storage-ui.xml listview 0
        sleep 2
        dump_ui /sdcard/picker-storage-list-ui.xml /tmp/picker-storage-ui.xml
      fi
      for attempt in $(seq 1 8); do
        if grep -qi 'Movies' /tmp/picker-storage-ui.xml; then break; fi
        echo "Scrolling Android internal storage to find Movies ($attempt/8)."
        adb shell input swipe 540 1500 540 650 450
        sleep 1
        dump_ui /sdcard/picker-storage-scroll-ui.xml /tmp/picker-storage-ui.xml
      done
      grep -qi 'Movies' /tmp/picker-storage-ui.xml || {
        echo "Movies folder is not visible in Android internal storage after scrolling." >&2
        cat /tmp/picker-storage-ui.xml
        exit 1
      }
      tap_target /tmp/picker-storage-ui.xml movies 0
    else
      if ! grep -qi 'Download' /tmp/picker-storage-ui.xml; then
        tap_target /tmp/picker-storage-ui.xml listview 0
        sleep 2
        dump_ui /sdcard/picker-storage-list-ui.xml /tmp/picker-storage-ui.xml
      fi
      for attempt in $(seq 1 8); do
        if grep -qi 'Download' /tmp/picker-storage-ui.xml; then break; fi
        adb shell input swipe 540 1500 540 650 450
        sleep 1
        dump_ui /sdcard/picker-storage-scroll-ui.xml /tmp/picker-storage-ui.xml
      done
      grep -qi 'Download' /tmp/picker-storage-ui.xml || {
        echo "Downloads folder is not visible in Android internal storage after scrolling." >&2
        cat /tmp/picker-storage-ui.xml
        exit 1
      }
      tap_target /tmp/picker-storage-ui.xml downloads 0
    fi
    sleep 3
    dump_ui /sdcard/picker-movies-ui.xml /tmp/picker-movies-ui.xml
  else
    tap_target /tmp/picker-roots-ui.xml downloads 0
    sleep 3
    dump_ui /sdcard/picker-movies-ui.xml /tmp/picker-movies-ui.xml
  fi
  echo "Picker hierarchy before fixture selection:"
  cat /tmp/picker-movies-ui.xml
fi

# In the Android 15 grid picker, long-press the selectable file card rather
# than its separate preview icon, which opens Google Photos.
longpress_target /tmp/picker-movies-ui.xml fixture 0
sleep 2
dump_ui /sdcard/picker-selected-ui.xml /tmp/picker-selected-ui.xml
if grep -q 'package="com.google.android.apps.photos"' /tmp/picker-selected-ui.xml; then
  echo "Long-press unexpectedly opened Photos instead of selecting the file." >&2
  cat /tmp/picker-selected-ui.xml
  exit 1
fi
tap_target /tmp/picker-selected-ui.xml confirm 0

sleep 20
dump_ui /sdcard/conversion-result-ui.xml /tmp/conversion-result-ui.xml
# Dismiss Android's first-run immersive-mode confirmation if it covers the app.
if grep -qi 'text="Got it"\|content-desc="Got it"' /tmp/conversion-result-ui.xml; then
  tap_target /tmp/conversion-result-ui.xml gotit 0
  sleep 2
  dump_ui /sdcard/conversion-result-ui-after-prompt.xml /tmp/conversion-result-ui.xml
fi
# The app writes the exported file to the public Downloads/MP4转MP3 folder.
# Read that exact path from the visible conversion result instead of searching
# app-private storage (the export is intentionally not stored there).
# Read the exact exported path reported by the app. The media provider may
# assign a collision suffix such as "(1)" when the same fixture is converted twice.
REMOTE_OUTPUT="$(python3 - <<'PY'
import re
import xml.etree.ElementTree as ET
root = ET.parse("/tmp/conversion-result-ui.xml").getroot()
text = " ".join(node.attrib.get("text", "") for node in root.iter("node"))
match = re.search(r"位置：内部存储/(Download/MP4转MP3/[^\\s<]+)", text)
if not match:
    raise SystemExit("Could not extract the app-reported Downloads path from the result UI.")
print("/sdcard/" + match.group(1))
PY
)"
for _ in $(seq 1 10); do
  if adb shell test -s "$REMOTE_OUTPUT"; then break; fi
  sleep 1
done
if [ -n "$REMOTE_OUTPUT" ] && adb shell test -s "$REMOTE_OUTPUT"; then
  adb pull "$REMOTE_OUTPUT" /tmp/android-clip-output.mp3
else
  echo "Android conversion result was shown, but the exported MP3 could not be read from Downloads."
  adb shell ls -la "/sdcard/Download/MP4转MP3" || true
  adb shell find /sdcard/Download -maxdepth 4 -type f -iname '*.mp3' -print || true
  cat /tmp/conversion-result-ui.xml
  adb logcat -d -s AndroidRuntime:E
  echo "Android conversion output file was not accessible at the app-reported Downloads path." >&2
  exit 1
fi
test -s /tmp/android-clip-output.mp3
vae_logs="$(adb logcat -d -s MP4toMP3:D)"
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE source=content-uri'; then
  echo "Expected Android VAE Engine to read the seekable SAF content URI directly." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE plan=NATIVE_DECODE_LAME'; then
  echo "Expected AAC input to use native decode plus LAME encoding." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi
if ! printf '%s\n' "$vae_logs" | grep -q 'VAE validation passed'; then
  echo "Expected VAE output validation to pass." >&2
  printf '%s\n' "$vae_logs"
  exit 1
fi
bytes="$(wc -c < /tmp/android-clip-output.mp3 | tr -d ' ')"
echo "Encoder output retrieved: $REMOTE_OUTPUT ($bytes bytes)"
python3 -c "import subprocess; d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','/tmp/android-clip-output.mp3']).decode()); assert 1.5 <= d <= 2.8, f'Expected ~2s Android clip, got {d:.3f}s'; print(f'PASS: Android MediaExtractor/MediaCodec/LAME produced a {d:.2f}s MP3 clip from a real MP4 fixture.')"
if adb logcat -d -s AndroidRuntime:E | grep -q 'FATAL EXCEPTION'; then
  adb logcat -d -s AndroidRuntime:E
  exit 1
fi
adb shell am force-stop com.shonzy.mp3converter
adb uninstall com.shonzy.mp3converter
echo "PASS: $APP_VERSION_LABEL used direct seekable-URI input, ran the VAE decode/encode plan, validated the MP3 output, and exited without a fatal runtime exception."
