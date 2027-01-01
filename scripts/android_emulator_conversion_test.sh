#!/usr/bin/env bash
set -euo pipefail

APK="project/app/build/outputs/apk/debug/app-debug.apk"
FIXTURE="android-clip-fixture.mp4"
REMOTE_DIR="/sdcard/Movies"
REMOTE_FIXTURE="$REMOTE_DIR/android-clip-fixture.mp4"

dump_ui() {
  local remote_path="$1"
  local local_path="$2"
  for attempt in $(seq 1 8); do
    echo "Capturing Android UI hierarchy ($attempt/8): $remote_path"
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

adb install "$APK"
adb push "$FIXTURE" "$REMOTE_FIXTURE"
adb shell ls -l "$REMOTE_FIXTURE"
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

if grep -q 'android-clip-fixture.mp4' /tmp/picker-ui.xml; then
  tap_target /tmp/picker-ui.xml fixture 0
else
  # On Android 15 the SAF picker opens in Recent and hides Movies behind Show roots.
  if grep -qi "Show roots\|content-desc=\"Show roots\"" /tmp/picker-ui.xml; then
    tap_target /tmp/picker-ui.xml roots 0
    sleep 2
    dump_ui /sdcard/picker-roots-ui.xml /tmp/picker-roots-ui.xml
  else
    cp /tmp/picker-ui.xml /tmp/picker-roots-ui.xml
  fi
  # The Android 15 picker root drawer exposes the emulator's internal storage
  # as "sdk_gphone64_x86_64"; enter it before selecting the Movies directory.
  if grep -q 'sdk_gphone64_x86_64' /tmp/picker-roots-ui.xml; then
    tap_target /tmp/picker-roots-ui.xml storage 0
    sleep 3
    dump_ui /sdcard/picker-storage-ui.xml /tmp/picker-storage-ui.xml
    # The storage root opens as a two-column folder grid; Movies may be below
    # the first viewport. Switch to list mode and scroll until it is visible.
    if ! grep -qi 'Movies' /tmp/picker-storage-ui.xml; then
      tap_target /tmp/picker-storage-ui.xml listview 0
      sleep 2
      dump_ui /sdcard/picker-storage-list-ui.xml /tmp/picker-storage-ui.xml
    fi
    for attempt in $(seq 1 8); do
      if grep -qi 'Movies' /tmp/picker-storage-ui.xml; then
        break
      fi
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

# In the Android 15 grid picker, the thumbnail's separate preview icon opens
# Google Photos. Long-press the exact filename label to select the file row.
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
for _ in $(seq 1 30); do
  adb shell find /sdcard -type f -iname '*.mp3' > /tmp/android-mp3-files.txt 2>/dev/null || true
  [ -s /tmp/android-mp3-files.txt ] && break
  sleep 1
done
if [ ! -s /tmp/android-mp3-files.txt ]; then
  adb shell run-as com.shonzy.mp3converter find . -type f -iname '*.mp3' > /tmp/android-mp3-files.txt
fi
if [ ! -s /tmp/android-mp3-files.txt ]; then
  cat /tmp/conversion-result-ui.xml
  adb logcat -d -s AndroidRuntime:E
  echo "Android conversion did not create an MP3 output." >&2
  exit 1
fi

echo "Reading the exact encoder output path from the app diagnostic log:"
DIAGNOSTICS="$(adb exec-out run-as com.shonzy.mp3converter cat files/diagnostics.log)"
printf "%s\n" "$DIAGNOSTICS" | tail -n 12
OUTPUT_PATH="$(printf "%s\n" "$DIAGNOSTICS" | sed -n 's/.*Starting MediaCodec + LAME;.*output=//p' | tail -n 1)"
case "$OUTPUT_PATH" in
  /data/user/0/com.shonzy.mp3converter/*) OUTPUT_REL="${OUTPUT_PATH#/data/user/0/com.shonzy.mp3converter/}" ;;
  *) echo "Could not resolve encoder output path from diagnostics: $OUTPUT_PATH" >&2; exit 1 ;;
esac
adb exec-out run-as com.shonzy.mp3converter cat "$OUTPUT_REL" > /tmp/android-clip-output.mp3
test -s /tmp/android-clip-output.mp3
bytes="$(wc -c < /tmp/android-clip-output.mp3 | tr -d ' ')"
echo "Encoder output retrieved: $OUTPUT_REL ($bytes bytes)"
python3 -c "import subprocess; d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','/tmp/android-clip-output.mp3']).decode()); assert 1.5 <= d <= 2.8, f'Expected ~2s Android clip, got {d:.3f}s'; print(f'PASS: Android MediaExtractor/MediaCodec/LAME produced a {d:.2f}s MP3 clip from a real MP4 fixture.')"
if adb logcat -d -s AndroidRuntime:E | grep -q 'FATAL EXCEPTION'; then
  adb logcat -d -s AndroidRuntime:E
  exit 1
fi
adb shell am force-stop com.shonzy.mp3converter
adb uninstall com.shonzy.mp3converter
echo "PASS: Android 1.6.0 debug APK installed, launched, converted a real MP4 clip, and exited without a fatal runtime exception."
