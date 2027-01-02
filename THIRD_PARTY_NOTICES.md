# Third-party notices — Video Audio Extractor 1.7 candidate

This document describes the 1.7 feature-branch candidate. The published production releases remain Android 1.6.1 and Windows 1.6.1.2; the 1.7 candidate assets in this branch are not deployed. The Android application is distributed under GNU GPL version 3; the complete license text is in LICENSE. These notices identify dependencies and do not grant codec patent rights or constitute a legal opinion.

## LAME Android wrapper
- Project: https://github.com/reubennguyen224/Lame-Wrapper-Android
- Exact revision: 9406e22a3fa7f19b6cd1af93030397287490bb13
- Maven coordinate: com.github.reubennguyen224:Lame-Wrapper-Android:9406e22a3fa7f19b6cd1af93030397287490bb13
- License stated by the fork README: GNU GPL version 3 or (at your option) any later version.
- The 1.7 release workflow now fetches this exact commit and packages `third_party/Lame-Wrapper-Android-9406e22a3fa7f19b6cd1af93030397287490bb13.zip` with a SHA-256 manifest and provenance report. The Android 1.7 source-package candidate was built and inspected in run 53232287936 (artifact 18439330653); its nested wrapper archive checksum matched the embedded SHA-256 manifest. The final tagged release package will still be revalidated when the release workflow runs.

The fork is based on https://github.com/naman14/TAndroidLame. The pinned upstream README at [revision 9406e22](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/README.md) states GPL version 3 or (at the user's option) any later version for the wrapper project. Its [Android.mk](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/androidlame/src/main/jni/Android.mk) compiles the bundled LAME C sources into the `androidlame` shared library. The pinned [version.h](https://github.com/reubennguyen224/Lame-Wrapper-Android/blob/9406e22a3fa7f19b6cd1af93030397287490bb13/androidlame/src/main/jni/libmp3lame/version.h) identifies the bundled encoder as LAME 3.100 and carries a GNU Library General Public License version 2-or-later notice. Preserve both the wrapper GPL notice and the individual LAME LGPL notices; the wrapper license does not erase file-level notices. The 1.7 Android release workflow starts from the published 1.6.1 source archive, whose release chain is built from the 1.5.1 source package derived from the native-engine source archive. Verify the exact wrapper archive is present in the final 1.7 source package before marking this gate complete.

## SmartAppUpdates Android library
- Project: https://github.com/cundong/SmartAppUpdates
- Binary: app/libs/smartappupdates-2.0.0.aar
- License: Apache License 2.0, as stated by the upstream project.
- A copy of Apache License 2.0 is provided at THIRD_PARTY_LICENSES/Apache-2.0.txt.
- Upstream source: https://github.com/cundong/SmartAppUpdates

The AndroidX dependencies retain their respective upstream licenses and notices.

## Corresponding source
The 1.7 source-package workflow produced candidate artifact 18474203934 in run 53320072215. The downloaded outer ZIP and nested source ZIP passed archive integrity checks. The nested project reports versionCode=12 and versionName=1.7.0; the exact pinned wrapper archive is present and its SHA-256 matches third_party/SHA256SUMS.txt. The signed release workflow will rebuild and revalidate the final source package after the release gate is approved. Build instructions and pinned dependency coordinates are documented in README.md.

This notice is informational and is not a substitute for reviewing upstream license files included in the source package.

## WebAssembly FFmpeg

### Published production site (main branch / 1.6.1 line)

- The production main branch still vendors `@ffmpeg/ffmpeg@0.12.10` (MIT wrapper) and `@ffmpeg/core@0.12.6`.
- The inspected upstream `ffmpeg.wasm` v0.12.10 Dockerfile builds FFmpeg n5.1.4 with `--enable-gpl` and links x264/x265. The inspected recipe does not enable `--enable-nonfree` or FDK-AAC. Treat this legacy core as GPL-enabled, not nonfree.
- This legacy core is excluded from the 1.7 feature-branch vendor tree; the 1.7 candidate replaces it with the custom FFmpeg 9.1 audio-only core described below. The production website remains on the legacy core until a separately validated 1.7 deployment.

### 1.7 feature-branch vendor

- JavaScript wrapper: `@ffmpeg/ffmpeg@0.13.0`, whose exact npm package declares MIT. The exact wrapper package tarball and pinned ffmpeg.wasm build-glue source are included in the corresponding-source archive.
- WebAssembly core: custom FFmpeg 9.1, official tag commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`. The archived `ffmpeg-config.mak` and configure log show GPL, version-3 and nonfree options disabled; `libavdevice` and `libswscale` are disabled. The upstream `@ffmpeg/core@0.13.0` GPL-2.0-or-later binary is not shipped by this custom-core candidate.
- External MP3 encoder: official LAME 4.1 source archive, pinned by SHA-256 `9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11`, statically linked. Its bundled `COPYING` file identifies the GNU Library General Public License Version 2 (June 1991), i.e. LGPL-2.0. Do not describe this particular LAME license as LGPL-2.1.
- Outputs verified in the custom-core browser suite: MP3 via libmp3lame, WAV/PCM and FLAC. The candidate also verifies MP3 stream-copy when the input codec already matches and no clip range is requested.
- Candidate file sizes: `ffmpeg-core.js` 216,582 bytes and `ffmpeg-core.wasm` 9,005,056 bytes. The currently published main-branch WASM core is 32,129,114 bytes. This is about a 72.0% reduction in the core WASM file only; it is not an installer/download-size comparison and does not establish a speed improvement.
- Build, browser regression and corresponding-source archive: [run 53218252465](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53218252465), artifact [18432208576](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53218252465/artifacts/18432208576). The 20-second encoded H.264/AAC fixture was 161,538,352 bytes; the browser automatically used WORKERFS and produced a valid 20.00-second MP3. MP3/WAV/FLAC, MP3 stream-copy and invalid clip-range tests also passed.
- The candidate is integrated into the 1.7 feature branch at commit [7246531](https://github.com/shonzy114514/MP4-to-MP3-Releases/commit/7246531c3003c3a49534f349aa60074ee49f2d21), but it is not deployed to production.

The wrapper/core distinction matters: the MIT license applies to the JavaScript wrapper, not to the FFmpeg WebAssembly binary. The upstream v0.13.0 core is GPL-2.0-or-later, but this 1.7 candidate uses the separately built FFmpeg 9.1 core with GPL/version-3/nonfree disabled. The MIT, GPL-2.0 and LGPL license texts included in the source package do not grant codec patent rights. See `docs/1.7-architecture-and-compliance.md` and `docs/1.7-release-gate.json`.

Upstream references:
- https://github.com/ffmpegwasm/ffmpeg.wasm/tree/v0.12.10
- https://github.com/ffmpegwasm/ffmpeg.wasm/tree/v0.13.0
- https://ffmpegwasm.netlify.app/docs/faq/
- https://ffmpeg.org/legal.html
- https://lame.sourceforge.io/

## LAME source provenance for 1.7

### Android's existing wrapper
- The pinned Android wrapper revision `9406e22a3fa7f19b6cd1af93030397287490bb13` bundles LAME C sources identifying themselves as LAME 3.100 in `version.h`.
- The wrapper README states GPL-3.0-or-later for the wrapper project. The bundled LAME C source files carry their own GNU Library General Public License version 2-or-later notices. Keep both sets of notices; the app's GPL-3.0-only license is not a substitute for preserving the LAME file-level notices.
- The corresponding-source package must retain the exact wrapper source archive and the applicable LGPL text. This is the Android dependency; it is separate from the LAME 4.1 source used by the Web and Windows candidate builds.

### Web and Windows 1.7 candidate builds
- The Web candidate has built and integrated the official LAME 4.1 source release from the LAME SourceForge file area, pinned by SHA-256 `9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11`. Windows candidate run 53330278281 compiled the pinned FFmpeg/LAME sources and passed the real MP4/AAC-to-MP3 regression plus source/configuration checks, but the normal GitHub Actions artifact upload failed because the repository's Actions artifact storage quota was exhausted. No candidate artifact was uploaded. A revised minimal profile now retains AAC decoding and MOV/MP4 demuxing while disabling the native AAC encoder and MOV muxer; it uses a pinned synthetic MP4/AAC fixture. Current candidate run 53335944834 is pending on the self-hosted runner. The upload remains a required gate and will not be bypassed; the user must clear Actions artifact storage if the next upload is rejected.
- The official LAME project identifies LAME as LGPL-licensed. The exact source archive and its `COPYING` file are included in each candidate corresponding-source bundle.
- The candidate build disables LAME's optional mpg123 decoder because FFmpeg performs input decoding; only the MP3 encoder library is required.
- The Web candidate is present only in the 1.7 feature branch; it has not replaced the production website. The Windows candidate is not yet integrated into the Windows application.

### LAME 4.1 static-link review required

The Web audio-only candidate links the official LAME 4.1 LGPL library statically into the FFmpeg WebAssembly core. The candidate source archive now includes the pinned FFmpeg source, pinned ffmpeg.wasm build-glue source, official LAME source archive and extracted source/COPYING, Dockerfile, build workflow, exact FFmpeg configure logs/configuration, wrapper package, project license and third-party notices. The build pipeline also verifies the source archive entries and SHA-256 manifest before integration. These materials are intended to let a recipient rebuild the core after modifying LAME. The modified-LAME rebuild/static relink test passed in run 53229494345. The exact LGPLv2.0 Section 6 requirements still need independent legal review; do not treat the source archive alone as legal approval.



#### Rebuild/relink procedure included with the candidate sources

The candidate source archive is structured so the complete FFmpeg WebAssembly build can be recreated from local pinned source archives. The modified-LAME rebuild/static relink test passed in [run 53229494345](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53229494345); the independent interpretation of the exact LGPL-2.0 Section 6 obligations remains pending:

1. Extract `FFmpeg-WASM-AUDIO-ONLY-CORRESPONDING-SOURCE.tar.gz`.
2. Extract the included `ffmpeg-wasm-<commit>.tar.gz` into a clean build-context directory.
3. Copy the included `Dockerfile.audio-only` into that build context.
4. Copy the included `ffmpeg-<commit>.tar.gz` to the build-context name `ffmpeg-9.1-source.tar.gz`, and copy `lame-4.1.tar.gz` to the build-context root.
5. To test a modified LAME library, modify the extracted LAME source, create a replacement `lame-4.1.tar.gz`, and update the expected LAME SHA-256 in the Dockerfile before building.
6. Rebuild with the pinned Emscripten image and the included Dockerfile, using `docker buildx build --file Dockerfile.audio-only --target exportor --build-arg FFMPEG_ST=yes --output type=local,dest=output .` from the build-context directory.

The exact source commits, Dockerfile, workflow, configuration logs and notices are included in the archive. The modified-LAME rebuild/static relink test passed in run 53229494345, demonstrating that the candidate can be rebuilt with a modified LAME source tree. Independent legal review of the precise LGPL-2.0 Section 6 requirements remains required before treating the LGPL relinkability gate as approved.

The first fully passing Web audio-only candidate run is [53216640712](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712), artifact [18432761376](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53216640712/artifacts/18432761376). It built FFmpeg 9.1 with GPL/version-3/nonfree disabled, disabled unused libavdevice/libswscale, passed browser MP3/WAV/FLAC conversion, MP3 direct stream-copy, invalid clip rejection and the 134,217,729-byte automatic WORKERFS fixture. This candidate has not been deployed to the production website. A follow-up workflow change in commit [d5c68ae](https://github.com/shonzy114514/MP4-to-MP3-Releases/commit/d5c68aeaafb42cb04ec31def9c5b8988e07f1f00) makes the build use local pinned source archives, validates the extracted corresponding-source package and is designed to integrate the validated wrapper/core into the 1.7 feature branch. That follow-up run has not yet completed.

## Web 1.7 audio-only core — verified candidate archive (2027-01-02)

The complete custom FFmpeg 9.1 audio-only candidate workflow passed in run [53218252465](https://github.com/shonzy114514/MP4-to-MP3-Releases/actions/runs/53218252465). All 18 job steps passed, including pinned source acquisition, custom core build, GPL/version-3/nonfree configuration checks, browser MP3/WAV/FLAC conversion, MP3 stream-copy, invalid clip-range rejection, the encoded large-media WORKERFS regression, corresponding-source assembly, checksum validation and feature-branch integration.

The workflow artifact `FFmpeg-WASM-audio-only-candidate` (artifact ID 18432208576; artifact ZIP digest `sha256:a8b80c819ba0c6fee0685e952e49d98b7843195b8026cc13ce155ed069f18a6d`) was downloaded and inspected. The outer `SHA256SUMS.txt` validates the core JS, core WASM and nested corresponding-source archive. The nested archive contains the exact ffmpeg.wasm build-glue source commit `446408e72652486ca7f759ee777440e93cc81d40`, FFmpeg 9.1 source commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5`, official LAME 4.1 source archive, wrapper npm tarball, Dockerfile, workflow, build logs, configuration files, project license and third-party notices. The nested FFmpeg and LAME source hashes were independently recomputed and matched the build report. A later candidate artifact 18439710353 from run 53232386012 was also downloaded and inspected: its outer ZIP SHA-256 is `51e7481811a0c77d2df518a9df63c28334ced819330fa2fa88efac7c9b881120`; the included `SHA256SUMS.txt` validated the core JS, core WASM and corresponding-source archive, and the FFmpeg/LAME source archive hashes matched the build report.

Candidate output sizes: `ffmpeg-core.js` 216,582 bytes; `ffmpeg-core.wasm` 9,005,056 bytes. Compared with the 32,129,114-byte legacy WASM core on main, the candidate core file is about 72.0% smaller. This comparison covers the WASM core file only, not the complete website or end-user download size, and it does not demonstrate faster conversion.

The source-bundle contents and checksum gate is approved. The LAME 4.1 `COPYING` file is LGPL-2.0 (GNU Library General Public License Version 2, June 1991), not LGPL-2.1. The modified-LAME rebuild/static relink test passed; independent legal review of the LGPL-2.0 Section 6 requirements remains pending. The candidate is integrated into the 1.7 feature branch only; it is not production deployed.


## Build-time tooling for the Web audio-only candidate

## Windows 1.7 FFmpeg distribution status

The current Windows application workflow still downloads the Gyan FFmpeg 9.1 Essentials binary archive (pinned by SHA-256). Its build-configuration check explicitly requires `--enable-gpl` and `--enable-version3`, and rejects `--enable-nonfree`. The portable application package includes the archive's `LICENSE` and `README.txt`, plus build information and executable hashes, but it does not yet include the complete corresponding FFmpeg source and external-library source package. The Windows FFmpeg source/license gate therefore remains pending.

A separate Windows audio-only candidate workflow builds FFmpeg 9.1 from pinned commit `74e4393595cf2b5857f0da925c4e0dd74ea306e5` with official LAME 4.1 source pinned by SHA-256 `9e429838b6f7d222c1c8b13aba22adf51a3dbb5e85ef835a1a9dc3d17967bb11`. It disables GPL, version-3 and nonfree components and enables the selected audio decoders, audio filters and `libmp3lame`. The revised candidate profile uses a pinned source-controlled synthetic MP4/AAC regression fixture and disables the native AAC encoder and MOV muxer. It retains AAC decoding and MOV/MP4 demuxing for input and MP3 encoding/muxing via LAME for output. This revised profile still requires runner-backed regression, corresponding-source artifact, checksum and distribution-notice verification before release. The candidate is not yet integrated into the Windows application. Its runner-backed MP4 regression, source bundle, checksums and distribution notices must pass review before it can replace the current runtime.

Do not treat the separate candidate build as evidence that the current Windows application already ships that LGPL-configured binary. The selected Windows runtime and its complete corresponding-source/license package must be verified before the Windows release gate can be approved.

### GNU Autoconf 2.73

- Used only to regenerate the configure script from the pinned LAME 4.1 source tree, whose configure input requires Autoconf 2.73 or newer.
- Exact GNU source archive: `autoconf-2.73.tar.gz`, SHA-256 `259ddfa3bddc799cfb81489cc0f17dfdf1bd6d1505dda53c0f45ff60d6a4f9a7`. The archive and its license materials are included in the corresponding-source package.
- Autoconf is a build-time tool and is not linked into or shipped in the FFmpeg WebAssembly runtime. The Autoconf configure-script exception applies to eligible generated configure output; it is not a blanket exception for the Autoconf program itself. Preserve the exact source archive and license materials when redistributing the build-source bundle.


## Codec patent and distribution-region review (open release gate)

Open-source software licenses and corresponding-source packages do not grant standard-essential codec patent rights. The following public information confirms that this gate cannot be closed merely by checking GPL/LGPL notices:

- **AAC:** Via Licensing Alliance announced a consolidated MPEG Audio patent pool on 16 December 2026, combining essential AAC and MPEG-H rights under one agreement; the separate AAC and MPEG-H programs remain available. The current MPEG Audio program describes a worldwide, non-exclusive license for licensable products that decode, encode and/or render data under those standards, and its FAQ says manufacturers/developers of end-user AAC/MPEG-H encoder or decoder products need a license. The published fee page lists the first 5,000 units per annual reset at $0 per unit, but all units must still be reported quarterly. It also lists a one-time $15,000 initial fee, reduced to $1,000 for a defined small entity (15 or fewer employees and annual gross revenue below US$1 million); whether this project or its distributor qualifies, and whether any license is required for the actual free-software distribution model, must not be assumed. Fees are described as due on sale/supply of encoder/decoder products rather than distribution of encoded bitstreams. The current AAC FAQ likewise says end-user products sold directly or through distribution are covered. These statements do not settle how a free software download, the application's AAC decoding path, or particular territories are treated. The Android, Windows and Web 1.7 paths can encounter AAC input, so qualified review of the actual product, distribution model and territories remains mandatory before release. See [Via LA's 16 December 2026 MPEG Audio announcement](https://www.via-la.com/via-licensing-alliance-launches-mpeg-audio-patent-pool/), [MPEG Audio program, fee schedule and FAQ](https://www.via-la.com/licensing-programs/mpeg-audio/) and [AAC licensing program](https://www.via-la.com/licensing-programs/aac/).
- **MP3:** Fraunhofer IIS states that the Technicolor/Fraunhofer licensing program for certain MP3-related patents and software ended on 23 April 2017. That historical program termination is not a blanket worldwide clearance of every implementation-specific or later patent claim. Keep the jurisdiction-specific review open. See [Fraunhofer IIS: MP3](https://www.iis.fraunhofer.de/en/ff/amm/consumer-electronics/mp3.html).
- **AVC/H.264:** Via Licensing Alliance's AVC/H.264 portfolio page, updated November 1, 2026, describes coverage for products including personal-computer software and mobile devices. The current Windows Gyan FFmpeg package contains GPL-enabled video components even though the app's user-facing task is audio extraction; the exact shipped binary, enabled components and intended territories must be reviewed. See [Via LA AVC/H.264 licensing program](https://www.via-la.com/licensing-programs/avc-h-264/).

These sources are issue-spotting evidence, not a determination that a particular license is required or that a particular distribution is cleared. Obtain a qualified, jurisdiction-specific review before publishing the 1.7 binaries. Keep this gate pending until the exact product/distribution scope and relevant territories are documented.
