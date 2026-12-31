# MP4 转 MP3

这是 MP4 转 MP3 Android 应用的公开发布与源代码仓库。

## 应用更新

应用内更新中心通过本仓库的 latest.json 获取最新版本信息，并提供 APK 下载。

## 版本发布规范

- 使用版本标签，例如 v1.5.0。
- APK 文件名统一为 MP4-to-MP3.apk。
- 正式版本必须通过签名证书、版本号、APK 完整性和差分包重建验证。
- 每个正式版本同时提供对应完整源码包与第三方许可声明。

## 源代码与许可证

从 1.5.0 起，组合应用按 GNU General Public License version 3（GPL-3.0-only）发布。完整许可证见本仓库 LICENSE 文件。正式版 Release 附带与 APK 对应的完整源代码包、第三方组件源码归档及许可文件。

第三方组件及其原始许可证以 THIRD_PARTY_NOTICES.md 和 THIRD_PARTY_LICENSES/ 为准。LAME Android wrapper 的对应源码按固定 commit 一并放入正式版源码包。

## 注意

源码包中不包含签名密钥、密码或 GitHub Secrets。不要将这些机密提交到公开仓库。
