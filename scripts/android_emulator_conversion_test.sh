#!/usr/bin/env bash
set -euo pipefail

APK="project/app/build/outputs/apk/debug/app-debug.apk"
FIXTURE="android-clip-fixture.mp4"
REMOTE_DIR="/sdcard/Download"
REMOTE_FIXTURE="$REMOTE_DIR/android-clip-fixture.mp4"

dump_ui() {
  local remote_path="$1"
  local local_path="$2"
  for attempt in $(seq 1 30); do
    echo "Capturing Android UI hierarchy ($attempt/30): $remote_path"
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

adb install "$APK"
adb push "$FIXTURE" "$REMOTE_FIXTURE"
adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file://$REMOTE_FIXTURE" >/dev/null
adb shell monkey -p com.shonzy.mp3converter 1
sleep 8
if ! adb shell pidof com.shonzy.mp3converter >/dev/null; then
  adb logcat -d -s AndroidRuntime:E
  echo "Android app process did not remain alive after launch." >&2
  exit 1
fi

CLIP_CONTROLS_READY=0
for attempt in $(seq 1 10); do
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
  tap_target /tmp/picker-ui.xml downloads 0
  sleep 3
  dump_ui /sdcard/picker-downloads-ui.xml /tmp/picker-downloads-ui.xml
  tap_target /tmp/picker-downloads-ui.xml fixture 0
fi

sleep 20
dump_ui /sdcard/conversion-result-ui.xml /tmp/conversion-result-ui.xml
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

echo "MP3 candidates found:"
while IFS= read -r candidate; do
  candidate="$(printf '%s' "$candidate" | tr -d '\\r')"
  [ -n "$candidate" ] || continue
  if [[ "$candidate" == /sdcard/* || "$candidate" == /storage/* ]]; then
    adb shell ls -l "$candidate" || true
    adb pull "$candidate" /tmp/android-candidate.mp3 >/dev/null 2>&1 || continue
  else
    adb exec-out run-as com.shonzy.mp3converter cat "$candidate" > /tmp/android-candidate.mp3 || continue
  fi
  bytes="$(wc -c < /tmp/android-candidate.mp3 | tr -d ' ')"
  echo "Candidate: $candidate ($bytes bytes)"
  if duration="$(ffprobe -v error -show_entries format=duration -of csv=p=0 /tmp/android-candidate.mp3 2>/tmp/android-ffprobe-error.txt)" && [ -n "$duration" ]; then
    cp /tmp/android-candidate.mp3 /tmp/android-clip-output.mp3
    echo "Valid MP3 candidate duration: $duration"
    break
  else
    cat /tmp/android-ffprobe-error.txt
    xxd -l 64 /tmp/android-candidate.mp3 || true
  fi
done < /tmp/android-mp3-files.txt

if [ ! -s /tmp/android-clip-output.mp3 ]; then
  echo "Android diagnostic log:"
  adb exec-out run-as com.shonzy.mp3converter cat files/diagnostics.log || true
  echo "Android output file listing:"
  adb shell find /sdcard/Download/MP4转MP3 -maxdepth 1 -type f -ls 2>/dev/null || true
  echo "Android runtime errors:"
  adb logcat -d -t 1000 -s AndroidRuntime:E || true
  echo "No valid MP3 was produced by Android conversion." >&2
  exit 1
fi
python3 -c "import subprocess; d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','/tmp/android-clip-output.mp3']).decode()); assert 1.5 <= d <= 2.8, f'Expected ~2s Android clip, got {d:.3f}s'; print(f'PASS: Android MediaExtractor/MediaCodec/LAME produced a {d:.2f}s MP3 clip from a real MP4 fixture.')"
if adb logcat -d -s AndroidRuntime:E | grep -q 'FATAL EXCEPTION'; then
  adb logcat -d -s AndroidRuntime:E
  exit 1
fi
adb shell am force-stop com.shonzy.mp3converter
adb uninstall com.shonzy.mp3converter
echo "PASS: Android 1.6.0 debug APK installed, launched, converted a real MP4 clip, and exited without a fatal runtime exception."
