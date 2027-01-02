# Third-party notices — MP4 转 MP3 1.5.0

This release is distributed as a combined Android application under GNU GPL version 3. The complete license text is in LICENSE.

## LAME Android wrapper
- Project: https://github.com/reubennguyen224/Lame-Wrapper-Android
- Exact revision: 9406e22a3fa7f19b6cd1af93030397287490bb13
- Maven coordinate: com.github.reubennguyen224:Lame-Wrapper-Android:9406e22a3fa7f19b6cd1af93030397287490bb13
- License stated by the fork README: GNU GPL version 3 or (at your option) any later version.
- The exact source archive is included in third_party/Lame-Wrapper-Android-9406e22a3fa7f19b6cd1af93030397287490bb13.zip in the corresponding-source package.

The fork is based on https://github.com/naman14/TAndroidLame. The pinned upstream README at [revision 9406e22](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/README.md) states GPL version 3 or (at the user's option) any later version for the wrapper project. Its [Android.mk](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/androidlame/src/main/jni/Android.mk) compiles the bundled LAME C sources into the `androidlame` shared library. The pinned [version.h](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/androidlame/src/main/jni/libmp3lame/version.h) identifies the bundled encoder as LAME 3.100 and carries a GNU Library General Public License version 2-or-later notice. Preserve both the wrapper GPL notice and the individual LAME LGPL notices; the wrapper license does not erase file-level notices. The 1.7 Android release workflow starts from the published 1.6.1 source archive, whose release chain is built from the 1.5.1 source package derived from the native-engine source archive. Verify the exact wrapper archive is present in the final 1.7 source package before marking this gate complete.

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

The Web audio-only candidate links the official LAME 4.1 LGPL library statically into the FFmpeg WebAssembly core. The candidate source archive now includes the pinned FFmpeg source, pinned ffmpeg.wasm build-glue source, official LAME source archive and extracted source/COPYING, Dockerfile, build workflow, exact FFmpeg configure logs/configuration, wrapper package, project license and third-party notices. The build pipeline also verifies the source archive entries and SHA-256 manifest before integration. These materials are intended to let a recipient rebuild the core after modifying LAME, but the practical relink procedure and the exact LGPLv2.1 Section 6 requirements still need independent review and a reproducible modified-LAME rebuild test. Do not treat the source archive alone as legal approval.



#### Rebuild/relink procedure included with the candidate sources

The candidate source archive is structured so the complete FFmpeg WebAssembly build can be recreated from local pinned source archives:

1. Extract `FFmpeg-WASM-AUDIO-ONLY-CORRESPONDING-SOURCE.tar.gz`.
2. Extract the included `ffmpeg-wasm-<commit>.tar.gz` into a clean build-context directory.
3. Copy the included `Dockerfile.audio-only` into that build context.
4. Copy the included `ffmpeg-<commit>.tar.gz` to the build-context name `ffmpeg-9.1-source.tar.gz`, and copy `lame-4.1.tar.gz` to the build-context root.
5. To test a modified LAME library, modify the extracted LAME source, create a replacement `lame-4.1.tar.gz`, and update the expected LAME SHA-256 in the Dockerfile before building.
6. Rebuild with the pinned Emscripten image and the included Dockerfile, using `docker buildx build --file Dockerfile.audio-only --target exportor --build-arg FFMPEG_ST=yes --output type=local,dest=output .` from the build-context directory.

The exact source commits, Dockerfile, workflow, configuration logs and notices are included in the archive. This is the intended technical relink route, but it has not yet been exercised with a modified LAME source tree; that reproducibility test and legal review remain required before treating the LGPL relinkability gate as approved.

The first fully passing Web audio-only candidate run is [53216640712](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712), artifact [18432761376](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712/artifacts/18432761376). It built FFmpeg 9.1 with GPL/version-3/nonfree disabled, disabled unused libavdevice/libswscale, passed browser MP3/WAV/FLAC conversion, MP3 direct stream-copy, invalid clip rejection and the 134,217,729-byte automatic WORKERFS fixture. This candidate has not been deployed to the production website. A follow-up workflow change in commit [d5c68ae](https://github.com/shonzy114514/MP4-to-MP3-Releases/commit/d5c68aeaafb42cb04ec31def9c5b8988e07f1f00) makes the build use local pinned source archives, validates the extracted corresponding-source package and is designed to integrate the validated wrapper/core into the 1.7 feature branch. That follow-up run has not yet completed.

## Web 1.7 audio-only FFmpeg candidate

- Build glue: ffmpeg.wasm v0.13.0 source commit `446408e`; the vendored JavaScript wrapper package `@ffmpeg/ffmpeg@0.13.0` declares MIT.
- FFmpeg: official FFmpeg 9.1 tag commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`; the candidate configure checks passed with GPL, version-3 and nonfree disabled.
- External encoder: official LAME 4.1 source archive, SHA-256 `9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11`; LAME identifies the project as LGPL-licensed.
- Enabled outputs: MP3 via libmp3lame, WAV/PCM and FLAC; the candidate enables common audio decoders and selected audio/container demuxers, while disabling libavdevice and libswscale.
- Browser evidence: run [53216640712](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712) passed MP3/WAV/FLAC, MP3 stream-copy, invalid-range rejection and a size-padded 134,217,729-byte MP4 fixture with a large `free` box automatically mounted through WORKERFS; this validates the threshold path but not a 128 MiB encoded media payload.
- Candidate artifact: [FFmpeg-WASM-audio-only-candidate, artifact 18432761376](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712/artifacts/18432761376). This is a CI artifact, not a production deployment or release.
- The current production site on `main` still serves the older 0.12.6 core until the feature branch integration and production deployment are separately validated.


The E2E workflows now add a separate synthetic but fully encoded 20-second MP4 fixture (65 Mbps CBR H.264 video plus two AAC tracks). The fixture was locally measured at 161,539,831 bytes and 20.000 seconds. The upstream 0.13.0 wrapper/core audit [53217625088](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53217625088) passed this encoded fixture, automatically using WORKERFS and producing a valid 20.00-second MP3. The custom FFmpeg 9.1 core also passed the same 161,538,352-byte/20-second fixture in run [53217576484](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53217576484), automatically using WORKERFS and producing a valid 20.00-second MP3. That run failed only in source assembly because the ffmpeg.wasm build-glue archive was omitted; commit [a829f4b](https://github.com/shonzy114514/MP4-to-MP3-Releases/commit/a829f4b2d66b1d2e9e9785c9b06964539e14bdfa) adds it, and run [53217948535](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53217948535) is pending to validate the complete source bundle and integrate the core. Do not describe the earlier padded fixture as a full large-media throughput benchmark.


## Web 1.7 custom audio-only core — verified candidate archive (2027-01-02)

The complete custom FFmpeg 9.1 audio-only candidate workflow passed in run [53218252465](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53218252465). All 18 job steps passed, including pinned source acquisition, custom core build, GPL/version-3/nonfree configuration checks, MP3/WAV/FLAC browser conversion, MP3 stream-copy, encoded large-media WORKERFS conversion, corresponding-source assembly, checksum validation and integration into the feature/1.7-foundation branch.

The workflow artifact FFmpeg-WASM-audio-only-candidate (artifact ID 18432208576, artifact digest sha256:a8b80c819ba0c6fee0685e952e49d98b7843195b8026cc13ce155ed069f18a6d) was downloaded and inspected. The outer SHA256SUMS.txt validates the core JS, core WASM and nested corresponding-source archive. The nested source archive contains the exact ffmpeg.wasm build-glue source commit 446408e72652486ca7f759ee777440e93cc81d40, FFmpeg 9.1 source commit 74e4393595cf2b5857f0da925c4e0dd74ea306e5, official LAME 4.1 source archive, wrapper npm tarball, Dockerfile, workflow, build logs, config files, project license and third-party notices. The nested FFmpeg and LAME source archive hashes were independently recomputed and matched BUILD-INFO.txt; LAME SHA-256 is 9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11.

Candidate output sizes: ffmpeg-core.js 216,582 bytes; ffmpeg-core.wasm 9,005,056 bytes. These are candidate core file sizes, not an installer-size or end-user download-size comparison. The build and source-bundle checks do not approve the LAME LGPLv2.1 static-link relinkability question; a modified-LAME rebuild/relink test and legal review remain pending. The candidate is integrated only into the 1.7 feature branch, not deployed to the production website.
