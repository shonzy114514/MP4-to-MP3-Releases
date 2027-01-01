# Third-party notices — MP4 转 MP3 1.5.0

This release is distributed as a combined Android application under GNU GPL version 3. The complete license text is in LICENSE.

## LAME Android wrapper
- Project: https://github.com/reubennguyen224/Lame-Wrapper-Android
- Exact revision: 9406e22a3fa7f19b6cd1af93030397287490bb13
- Maven coordinate: com.github.reubennguyen224:Lame-Wrapper-Android:9406e22a3fa7f19b6cd1af93030397287490bb13
- License stated by the fork README: GNU GPL version 3 or (at your option) any later version.
- The exact source archive is included in third_party/Lame-Wrapper-Android-9406e22a3fa7f19b6cd1af93030397287490bb13.zip in the corresponding-source package.

The fork is based on https://github.com/naman14/TAndroidLame. Preserve all copyright and license notices in the source archive. The LAME encoder's own notices remain applicable to its files.

## SmartAppUpdates Android library
- Project: https://github.com/cundong/SmartAppUpdates
- Binary: app/libs/smartappupdates-2.0.0.aar
- License: Apache License 2.0, as stated by the upstream project.
- A copy of Apache License 2.0 is provided at THIRD_PARTY_LICENSES/Apache-2.0.txt.
- Upstream source: https://github.com/cundong/SmartAppUpdates

The AndroidX dependencies retain their respective upstream licenses and notices.

## Corresponding source
The release source archive contains the complete application project, local AAR dependency, this notice, license texts, and the exact pinned LAME wrapper source archive. Build instructions and pinned dependency coordinates are documented in README-1.5.0.md.

This notice is informational and is not a substitute for reviewing upstream license files included in the source package.

## WebAssembly FFmpeg

The web converter vendors the following packages from unpkg at the exact versions used by the application:

- `@ffmpeg/ffmpeg@0.12.10` — the JavaScript wrapper package declares MIT. Its upstream license text is included as `THIRD_PARTY_LICENSES/MIT-ffmpeg-wasm.txt`.
- `@ffmpeg/core@0.12.6` — this package contains WebAssembly compiled from FFmpeg C code. The npm package metadata declares MIT, while the upstream ffmpeg.wasm FAQ states that the core follows GPL-2.0-or-later and the licenses of FFmpeg and its external libraries. Treat the core as GPL-2.0-or-later for distribution review until the exact 0.12.6 core source and build configuration are pinned and reconciled.

The applicable GPL-2.0 and LGPL-2.1 license texts are included in `THIRD_PARTY_LICENSES/GPL-2.0.txt` and `THIRD_PARTY_LICENSES/LGPL-2.1.txt`. These texts do not replace the need to identify the exact FFmpeg revision, build flags, and every enabled external library. The 1.7 release gate remains open until the corresponding source and license notices for the exact core build are included.

Upstream references:
- https://github.com/ffmpegwasm/ffmpeg.wasm/tree/v0.12.10
- https://unpkg.com/@ffmpeg/core@0.12.6/package.json
- https://ffmpegwasm.netlify.app/docs/faq/
- https://ffmpeg.org/legal.html
