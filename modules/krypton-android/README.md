# Motiquies Krypton Android 1.0

Motiquies Krypton 是供 Zalith Launcher 2 选择的安卓渲染器插件，用于 Motiquies 的 Minecraft 1.21.1。它基于 BZLZHH 的 NG-GL4ES，以及 gl4es 和 gl4es-114-extra。Motiquies 修改了采样器编号上限和删除当前帧缓冲区时的绑定恢复，并提供安卓打包元数据。原作者及依赖署名见 [licenses](licenses)。

## 玩家安装

1. 从发布页下载 `Motiquies-Krypton-Android-1.0.apk` 并装到手机上。
2. 在 Zalith 中导入 Motiquies 的标准整合包 ZIP。到该实例的「版本配置」，选择 **Motiquies Krypton 1.0**。
3. 在同一实例中禁用 **SFPEW 兼容层（渲染器插件）**，再启动游戏。此前使用 QA2 的玩家安装 1.0 后同样要选中 1.0，确认 SFPEW 处于禁用状态。

APK 安装后由 Zalith 发现，安装包没有桌面启动图标。正式版的应用 ID 为 `org.motiquies.kryptoncompat`。QA2 使用独立测试应用 ID，两个版本可同时安装。客户端 ZIP、渲染器 APK 与 Zalith Launcher 是三个独立下载。 [安卓图文指南](https://motiquies.yuchan.moe/help/launcher-import.html#android-renderer)

该发布 APK 保留玩家确认稳定的 QA2 两个原生库的完整字节，发布版更新了 Android 签名、应用 ID、渲染器 ID 和显示版本。游戏画面、远景、光影和单人存档的表现取决于设备和图形设置。

## 从源码构建

需要 Git、Python 3.10 或更新版本、Android SDK Platform 35、NDK `28.2.13676358`、SDK CMake `3.22.1` 和 Build Tools `35.0.0`。对应上游和两个子模块的提交写在 [依赖锁](dependencies.lock.json)。

```sh
git clone https://github.com/BZLZHH/NG-GL4ES ../upstream-krypton
git -C ../upstream-krypton checkout --detach 6e153a1622a8d9ef903f7975aafbef2453571bab
git -C ../upstream-krypton submodule update --init --recursive
python modules/krypton-android/build.py --source ../upstream-krypton --sdk "$ANDROID_HOME" --work ../krypton-build --output ../krypton-libs
python modules/krypton-android/pack.py --sdk "$ANDROID_HOME" --libraries ../krypton-libs --output ../krypton-release-unsigned.apk
```

上述构建从指定提交导出干净源文件，在独立工作目录应用两个补丁，然后为 `arm64-v8a` 和 `x86_64` 构建。Windows PowerShell 下用 `$env:ANDROID_HOME` 指向 SDK。重新构建的库与发布库具有相同的 ABI 和导出符号，二进制哈希有差异。自建 APK 用 SDK 的 `apksigner` 及自己的密钥签名。官方签名由发布者管理。

发行方用 `pack.py --verified-qa2 <APK>` 可重新封装已测试的两个原生库。该入口会校验固定的 QA2 APK 及两个库指纹，并附带补丁、来源清单和许可声明。

## 许可与来源

- NG-GL4ES、gl4es 与 NG-GL4ES 内采用的 cJSON 保留原 MIT 署名和文本。
- glslang 按固定提交的完整许可文件分发，SPIRV-Cross 按其 Apache、MIT 及随源码列明的附加声明保留版权信息。
- 从 Android NDK 静态链接的运行时随包附带 NDK 声明。
- APK 的插件发现元数据可对照 [NGG-FCLRendererPlugin R0.4.5](https://github.com/BZLZHH/NGG-FCLRendererPlugin/tree/R0.4.5) 及 Zalith 的渲染器插件接口。封包包含自行编写的 Manifest、项目补丁及依赖对应的原生库。
