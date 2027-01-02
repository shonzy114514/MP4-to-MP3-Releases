# 视频音频提取器 1.7.0（开发候选）

> **1.7.0 尚未正式发布。** 当前生产版本仍为 Android 1.6.1（versionCode 11）和 Windows 1.6.1.2（versionCode 6）；生产网站也尚未部署 1.7。此分支和 Draft PR 中的文件均属于候选实现，不应当作正式更新包。

## 三端实现状态

### Android
- 候选版本：1.7.0，versionCode 12。
- 使用 Android MediaExtractor / MediaCodec 解码音轨，并通过固定 revision 的 LAME Android wrapper 编码 MP3。
- VAE Engine 包含探测、规划、执行、验证和恢复流程；当前测试覆盖 MP4/AAC、MP4/MP3、WebM VP9/Opus、剪辑、MP3 直接复制及非 seekable ContentProvider 输入暂存。
- 更新对话框支持立即更新、稍后提醒和按版本抑制提示。
- 现有 CI 证据是 Debug APK 与模拟器回归；正式签名 APK、证书连续性和生产更新回归仍待完成。

### Web
- 1.7 分支使用 `@ffmpeg/ffmpeg@0.13.0`，配合自建 FFmpeg 9.1 audio-only WebAssembly core。
- 候选输出：MP3、WAV/PCM、FLAC；当前转换选择第一个音轨。
- 对较大的输入文件使用 Emscripten WORKERFS 减少输入侧重复拷贝；这不消除输出缓冲区和设备内存限制。
- 浏览器测试覆盖 MP4/AAC、多音轨、MP3 stream-copy、剪辑、WebM、MKV、MOV，以及大文件 WORKERFS 路径。
- 候选 core 和对应源码包已通过构建、哈希和浏览器回归；LAME 静态链接的 LGPL-2.0 Section 6 仍需独立法律审查。

### Windows
- .NET 8 / WPF 桌面应用，当前 UI 仍只提供 MP3 输出。
- 1.7 的 VAE Engine 和启动更新提示已有构建、单元测试和媒体 smoke-test 证据。
- 当前应用构建仍使用 Gyan FFmpeg 9.1 Essentials GPLv3 binary；其完整对应源码和外部库源码分发包尚未完成。
- 另一个 FFmpeg 9.1 + LAME 4.1 audio-only 候选正在验证，尚未集成进 Windows 应用。它不能被误认为当前应用已经切换到 LGPL 配置。
- 当前 Windows build/publish workflow 没有 Authenticode 签名或签名验证步骤，也没有引用代码签名证书；因此不能把 1.7 Windows EXE/安装包标记为已签名。Windows 签名门禁仍待处理。

## 构建与验证

- Android：JDK 17、Android SDK 35、AGP 8.7.3、Kotlin 2.0.21。开发验证工作流会构建 Debug APK；正式工作流只有在 release gate 通过后才使用固定签名密钥构建正式 APK。
- Web：运行分支中的 FFmpeg WASM build、source-package 和 browser regression workflows。
- Windows：运行 Windows Desktop build、VAE planning/smoke tests、update integration tests，以及单独的 FFmpeg candidate workflow。
- 不要把 Debug APK、未签名包或未完成来源审查的 FFmpeg 候选当作正式发布包。

## 更新元数据

- Android：`latest.json`
- Windows：`windows-latest.json`

这两个文件当前仍指向生产版 1.6.1 / 1.6.1.2。1.7 发布前必须核对版本号、下载 URL、签名、完整包和差分包 SHA-256，并实际重建差分更新目标 APK。

## 许可证与分发说明

- Android 组合应用按 GPL-3.0-only 发布；固定 Android LAME wrapper 声明 GPL-3.0-or-later，其捆绑 LAME 3.100 源文件另有 LGPL-2.0-or-later notices。
- Web/Windows 候选使用的 LAME 4.1 源归档包含 LGPL-2.0 的 COPYING。Web 候选静态链接 LAME，源码包提供重建输入和修改 LAME 后重新构建的 CI 证据，但这不等于独立法律审查已经通过。
- FFmpeg 默认代码主要为 LGPL-2.1-or-later；启用可选 GPL 组件会改变二进制的适用许可。当前 Windows Gyan binary 经构建配置检查确认启用了 GPL 和 version 3。FFmpeg 官方法律说明要求检查实际 configure flags、对应源码及外部库许可；见 [FFmpeg Legal](https://www.ffmpeg.org/legal.html)。
- 许可文本和源码归档不授予 AAC、MP3 或其他编码标准的专利许可。codec patent 和分发地区审查仍是发布门禁。

完整依赖来源、许可证和候选构建证据见 `THIRD_PARTY_NOTICES.md`、`THIRD_PARTY_LICENSES/`、`docs/1.7-architecture-and-compliance.md` 和 `docs/1.7-release-gate.json`。
