import re
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 4:
    raise SystemExit("usage: android_emulator_ui_tap.py UI_XML selector index")

path, selector, raw_index = sys.argv[1:]
index = int(raw_index)
root = ET.parse(path).getroot()
all_nodes = list(root.iter("node"))
parents = {child: parent for parent in root.iter() for child in parent}

if selector == "edit":
    nodes = [n for n in all_nodes if "edittext" in n.attrib.get("class", "").lower()]
    if not nodes:
        print("UI nodes:", file=sys.stderr)
        for n in all_nodes:
            print(n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), file=sys.stderr)
elif selector == "button":
    candidates = [n for n in all_nodes if n.attrib.get("clickable") == "true"]
    keywords = ("mp4", "video", "select", "choose", "convert", "选择", "选取", "转换", "视频")
    nodes = [n for n in candidates if any(k in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower() for k in keywords)]
    if not nodes:
        nodes = [n for n in candidates if "button" in n.attrib.get("class", "").lower()]
    if not nodes:
        print("Clickable UI nodes:", file=sys.stderr)
        for n in candidates:
            print(n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), file=sys.stderr)
elif selector == "wait":
    nodes = [n for n in all_nodes if n.attrib.get("text", "").strip().lower() == "wait"]
    if not nodes:
        print("Android system ANR Wait control not found.", file=sys.stderr)
elif selector == "gotit":
    nodes = [n for n in all_nodes if (n.attrib.get("text", "").strip().lower() == "got it" or n.attrib.get("content-desc", "").strip().lower() == "got it")]
elif selector == "fixture":
    # Prefer the clickable row/ancestor over the filename TextView itself.
    # Some Android 15 media pickers open a preview when the label is tapped.
    nodes = []
    seen = set()
    for label in all_nodes:
        label_text = label.attrib.get("text", "").strip().lower()
        # Ignore the separate "Preview the file ..." content description;
        # target only the visible filename text inside the selectable row.
        if label_text != "android-clip-fixture.mp4":
            continue
        candidate = label
        while candidate is not None and candidate.attrib.get("clickable") != "true":
            candidate = parents.get(candidate)
        if candidate is not None and candidate not in seen and candidate.attrib.get("bounds"):
            seen.add(candidate)
            nodes.append(candidate)
    if not nodes:
        nodes = [n for n in all_nodes if "android-clip-fixture.mp4" in n.attrib.get("text", "") or "android-clip-fixture.mp4" in n.attrib.get("content-desc", "")]
    if not nodes:
        print("Android file row candidates:", file=sys.stderr)
        for n in all_nodes:
            if "fixture" in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower():
                print(n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
elif selector == "confirm":
    keywords = ("select", "open", "use", "done", "choose", "选择", "选取", "打开", "完成", "選取", "開啟")
    nodes = [n for n in all_nodes if n.attrib.get("clickable") == "true" and any(k in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower() for k in keywords)]
    if not nodes:
        print("No confirm-selection control found. Picker controls:", file=sys.stderr)
        for n in all_nodes:
            if n.attrib.get("text") or n.attrib.get("content-desc"):
                print(repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("class", ""), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
elif selector == "roots":
    nodes = [n for n in all_nodes if n.attrib.get("clickable") == "true" and "root" in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower()]
    if not nodes:
        print("Android file-picker root controls:", file=sys.stderr)
        for n in all_nodes:
            if n.attrib.get("text") or n.attrib.get("content-desc"):
                print(repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("class", ""), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
elif selector == "storage":
    # Android 15 SAF exposes the emulator's internal storage by device name.
    nodes = []
    seen = set()
    for label in all_nodes:
        label_text = (label.attrib.get("text", "") + " " + label.attrib.get("content-desc", "")).strip().lower()
        if "sdk_gphone64_x86_64" not in label_text and "internal storage" not in label_text:
            continue
        candidate = label
        while candidate is not None and candidate.attrib.get("clickable") != "true":
            candidate = parents.get(candidate)
        if candidate is None:
            candidate = label
        if candidate not in seen and candidate.attrib.get("bounds"):
            seen.add(candidate)
            nodes.append(candidate)
    if not nodes:
        print("Android file-picker internal storage control not found.", file=sys.stderr)
        for n in all_nodes:
            if n.attrib.get("text") or n.attrib.get("content-desc"):
                print(repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("class", ""), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
elif selector == "movies":
    # Resolve the Movies storage row or its clickable ancestor in SAF.
    nodes = []
    seen = set()
    for label in all_nodes:
        label_text = (label.attrib.get("text", "") + " " + label.attrib.get("content-desc", "")).strip().lower()
        if "movie" not in label_text:
            continue
        candidate = label
        while candidate is not None and candidate.attrib.get("clickable") != "true":
            candidate = parents.get(candidate)
        if candidate is None:
            candidate = label
        if candidate not in seen and candidate.attrib.get("bounds"):
            seen.add(candidate)
            nodes.append(candidate)
    if not nodes:
        print("Android file-picker Movies controls not found.", file=sys.stderr)
        for n in all_nodes:
            if n.attrib.get("text") or n.attrib.get("content-desc"):
                print(repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("class", ""), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
elif selector == "downloads":
    # Android's SAF picker often exposes the "Downloads" label on a
    # non-clickable TextView while its clickable row is a parent node.
    # Resolve the nearest clickable ancestor instead of requiring the
    # label node itself to be clickable.
    nodes = []
    seen = set()
    for label in all_nodes:
        label_text = (label.attrib.get("text", "") + " " + label.attrib.get("content-desc", "")).strip().lower()
        if "download" not in label_text:
            continue
        candidate = label
        while candidate is not None and candidate.attrib.get("clickable") != "true":
            candidate = parents.get(candidate)
        if candidate is None:
            candidate = label
        if candidate not in seen and candidate.attrib.get("bounds"):
            seen.add(candidate)
            nodes.append(candidate)
    if not nodes:
        print("Android file-picker nodes (text/content-desc/class/bounds/clickable):", file=sys.stderr)
        for n in all_nodes:
            if n.attrib.get("text") or n.attrib.get("content-desc"):
                print(repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("class", ""), n.attrib.get("bounds", ""), n.attrib.get("clickable", ""), file=sys.stderr)
else:
    raise SystemExit("unknown selector: " + selector)

if selector == "fixture" and nodes:
    n = nodes[index] if 0 <= index < len(nodes) else nodes[0]
    print("Fixture target:", n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), "clickable=" + n.attrib.get("clickable", ""), file=sys.stderr)
if index < 0 or index >= len(nodes):
    raise SystemExit(f"UI target {selector}[{index}] not found; {len(nodes)} matching nodes")
match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", nodes[index].attrib.get("bounds", ""))
if not match:
    raise SystemExit("invalid UI bounds: " + nodes[index].attrib.get("bounds", ""))
x1, y1, x2, y2 = map(int, match.groups())
print((x1 + x2) // 2, (y1 + y2) // 2)
