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

The web converter currently vendors:
- `@ffmpeg/ffmpeg@0.12.10` — JavaScript wrapper, MIT license. The upstream MIT notice is included as `THIRD_PARTY_LICENSES/MIT-ffmpeg-wasm.txt`.
- `@ffmpeg/core@0.12.6` — FFmpeg WebAssembly core. The npm package metadata declares MIT, but the inspected upstream `v0.12.10` Dockerfile (the tag whose core package version is 0.12.6) builds FFmpeg n5.1.4 with `--enable-gpl` and links x264/x265. The inspected recipe does not enable `--enable-nonfree` or FDK-AAC. Treat the effective FFmpeg core as GPL-enabled, not nonfree. The exact deployed binary provenance, corresponding source and external-library notices still require verification before the 1.7 distribution gate can be approved.

The inspected upstream build recipe is https://github.com/ffmpegwasm/ffmpeg.wasm/blob/v0.12.10/Dockerfile. It pins FFmpeg n5.1.4 and enables GPL components. The exact npm binary/source correspondence and all external-library source obligations remain to be verified; the `ffmpeg.wasm-core` archived script is not used as proof of the v0.12.10 package build.

The MIT, GPL-2.0, and LGPL-2.1 license texts are included in `THIRD_PARTY_LICENSES`. These notices do not grant codec patent rights and do not by themselves prove that a binary build is redistributable. See `docs/1.7-architecture-and-compliance.md` and `docs/1.7-release-gate.json`.

Upstream references:
- https://github.com/ffmpegwasm/ffmpeg.wasm/tree/v0.12.10
- https://github.com/ffmpegwasm/ffmpeg.wasm-core/tree/n4.3.1-wasm
- https://ffmpegwasm.netlify.app/docs/faq/
- https://ffmpeg.org/legal.html

## LAME source provenance for 1.7

### Android's existing wrapper
- The pinned Android wrapper revision `9406e22a3fa7f19b6cd1af93030397287490bb13` bundles LAME C sources identifying themselves as LAME 3.100 in `version.h`.
- The wrapper README states GPL-3.0-or-later for the wrapper project. The bundled LAME C source files carry their own GNU Library General Public License version 2-or-later notices. Keep both sets of notices; the app's GPL-3.0-only license is not a substitute for preserving the LAME file-level notices.
- The corresponding-source package must retain the exact wrapper source archive and the applicable LGPL text. This is the Android dependency; it is separate from the LAME 4.1 source used by the Web and Windows candidate builds.

### Web and Windows 1.7 candidate builds
- Both candidate build pipelines use the official LAME 4.1 source release from the LAME SourceForge file area, pinned by SHA-256 `9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11`.
- The official LAME project identifies LAME as LGPL-licensed. The exact source archive and its `COPYING` file are included in each candidate corresponding-source bundle.
- The candidate build disables LAME's optional mpg123 decoder because FFmpeg performs input decoding; only the MP3 encoder library is required.
- These are candidate build inputs only. They have not replaced the production Web or Windows binaries until their full build, conversion tests, source-bundle checks and release-gate review pass.

### LAME 4.1 static-link review required

The Web audio-only candidate links the official LAME 4.1 LGPL library statically into the FFmpeg WebAssembly core. The pinned source archive and COPYING file are included in the candidate build audit, but the current artifact recipe does not yet demonstrate a complete relinking path for a modified LAME library. Before distribution, provide and verify suitable relink materials (including relevant application object files and exact link instructions) or use a compliant shared/side-module strategy. The LAME source archive by itself is not treated as sufficient proof of LGPL compliance. This remains a pending 1.7 release-gate item.
