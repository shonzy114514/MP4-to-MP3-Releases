#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-v13}"
APK="${APK_PATH:-project/app/build/outputs/apk/debug/app-debug.apk}"
ADB_BIN="$(command -v adb)"
REMOTE_UI="/sdcard/vae-update-dialog.xml"
LOCAL_UI="/tmp/vae-update-dialog.xml"

adb() { timeout 10s "$ADB_BIN" "$@"; }
dump_ui() {
  for attempt in $(seq 1 5); do
    adb shell uiautomator dump "$REMOTE_UI" >/tmp/vae-uiautomator.log 2>&1 || true
    if adb pull "$REMOTE_UI" "$LOCAL_UI" >/dev/null 2>&1 && grep -q '<hierarchy' "$LOCAL_UI"; then return 0; fi
    sleep 2
  done
  cat /tmp/vae-uiautomator.log || true
  adb logcat -d -t 250 | tail -n 150 || true
  return 1
}
tap_text() {
  local label="$1"
  local coords
  coords="$(python3 scripts/android_emulator_ui_tap.py "$LOCAL_UI" "text:$label" 0)"
  adb shell input tap $coords
}
tap_update_button() {
  if grep -Fq '检查应用更新' "$LOCAL_UI"; then
    tap_text '检查应用更新'
  elif grep -Fq 'Check for updates' "$LOCAL_UI"; then
    tap_text 'Check for updates'
  else
    echo "Update button was not found in the open drawer." >&2
    cat "$LOCAL_UI"
    return 1
  fi
}
wait_for_text() {
  local label="$1"
  local attempts="${2:-35}"
  for _ in $(seq 1 "$attempts"); do
    dump_ui
    if grep -Fq "$label" "$LOCAL_UI"; then return 0; fi
    sleep 2
  done
  echo "Timed out waiting for UI text: $label" >&2
  cat "$LOCAL_UI" || true
  adb logcat -d -t 350 | tail -n 180 || true
  return 1
}

if [ ! -s "$APK" ]; then echo "Missing Android debug APK: $APK" >&2; exit 1; fi
adb install -r "$APK"
adb shell monkey -p com.shonzy.mp3converter 1 >/dev/null
sleep 5
dump_ui
if ! grep -Eq '检查应用更新|Check for updates' "$LOCAL_UI"; then
  tap_text '打开侧栏'
  sleep 2
  dump_ui
fi
tap_update_button
wait_for_text '立即更新' 45
grep -Fq '网络连接提示：更新下载可能受到 VPN、代理或网络线路影响。' "$LOCAL_UI"
grep -Fq '稍后提醒' "$LOCAL_UI"
grep -Fq '不再提醒此版本' "$LOCAL_UI"

if [ "$MODE" = "v13" ]; then
  grep -Fq '1.7.1-test' "$LOCAL_UI"
  tap_text '不再提醒此版本'
  sleep 2
  wait_for_text '已关闭版本 1.7.1-test 的更新提醒' 8
  tap_update_button
  wait_for_text '已关闭此版本提醒' 20
  if grep -Fq '不再提醒此版本' "$LOCAL_UI"; then
    echo "Ignored version unexpectedly showed the update dialog again." >&2
    cat "$LOCAL_UI"
    exit 1
  fi
  echo "PASS: Android 1.7 update dialog supports ignore-this-version and suppresses only that version."
elif [ "$MODE" = "v14" ]; then
  grep -Fq '1.7.2-test' "$LOCAL_UI"
  tap_text '稍后提醒'
  sleep 2
  wait_for_text '已暂缓更新' 8
  tap_update_button
  wait_for_text '立即更新' 45
  grep -Fq '1.7.2-test' "$LOCAL_UI"
  tap_text '稍后提醒'
  sleep 1
  echo "PASS: Android 1.7 prompts again for a higher version and Later does not suppress it."
  adb shell am force-stop com.shonzy.mp3converter
  adb uninstall com.shonzy.mp3converter >/dev/null
else
  echo "Unknown dialog test mode: $MODE" >&2
  exit 1
fi
