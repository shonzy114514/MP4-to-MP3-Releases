import re
import sys
import xml.etree.ElementTree as ET

if len(sys.argv) != 4:
    raise SystemExit("usage: android_emulator_ui_tap.py UI_XML selector index")

path, selector, raw_index = sys.argv[1:]
index = int(raw_index)
root = ET.parse(path).getroot()

if selector == "edit":
    nodes = [n for n in root.iter("node") if "edittext" in n.attrib.get("class", "").lower()]
    if not nodes:
        print("UI nodes:", file=sys.stderr)
        for n in root.iter("node"):
            print(n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), file=sys.stderr)
elif selector == "button":
    candidates = [n for n in root.iter("node") if n.attrib.get("clickable") == "true"]
    keywords = ("mp4", "video", "select", "choose", "convert", "选择", "选取", "转换", "视频")
    nodes = [n for n in candidates if any(k in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower() for k in keywords)]
    if not nodes:
        nodes = [n for n in candidates if "button" in n.attrib.get("class", "").lower()]
    if not nodes:
        print("Clickable UI nodes:", file=sys.stderr)
        for n in candidates:
            print(n.attrib.get("class", ""), repr(n.attrib.get("text", "")), repr(n.attrib.get("content-desc", "")), n.attrib.get("bounds", ""), file=sys.stderr)
elif selector == "fixture":
    nodes = [n for n in root.iter("node") if "android-clip-fixture.mp4" in n.attrib.get("text", "") or "android-clip-fixture.mp4" in n.attrib.get("content-desc", "")]
elif selector == "downloads":
    nodes = [
        n for n in root.iter("node")
        if n.attrib.get("clickable") == "true"
        and "download" in (n.attrib.get("text", "") + " " + n.attrib.get("content-desc", "")).lower()
    ]
else:
    raise SystemExit("unknown selector: " + selector)

if index < 0 or index >= len(nodes):
    raise SystemExit(f"UI target {selector}[{index}] not found; {len(nodes)} matching nodes")
match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", nodes[index].attrib["bounds"])
if not match:
    raise SystemExit("invalid UI bounds: " + nodes[index].attrib.get("bounds", ""))
x1, y1, x2, y2 = map(int, match.groups())
print((x1 + x2) // 2, (y1 + y2) // 2)
