import json
import os
import sys
from pathlib import Path

if len(sys.argv) != 2 or sys.argv[1] not in {"v13", "v14"}:
    raise SystemExit("Usage: write_android_test_update_source.py v13|v14")
version = sys.argv[1]
branch = os.environ.get("GITHUB_REF_NAME", "feature/1.7-foundation")
manifest = f"android-update-dialog-manifest-{version}.json"
config = {
    "domesticManifestUrl": f"https://raw.githubusercontent.com/shonzy114514/MP4-to-MP3-Releases/{branch}/tests/fixtures/{manifest}",
    "githubManifestUrl": "",
    "allowedArtifactHosts": []
}
target = Path("project/app/src/main/assets/update-sources.json")
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Configured Android emulator update manifest: {config['domesticManifestUrl']}")
