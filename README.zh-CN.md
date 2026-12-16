# UniXNU sheng

[English](README.md)

本分支的改动专为在小米平板6S Pro 12.4（`sheng`）上运行macOS而开发。主要测试环境为国行12GiB机型上的macOS 27.3（`26C5035r`）。

该平板搭载高通SM8550。设备配置选用[UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common)。同一分支可以构建所有系统配置，通过`--os 17|26|27`选择目标。目前主要维护27系列配置。

下文以上游[`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng)的`639d6a0`版本为对照。

## 已修复的问题（macOS 27.3）

适用范围：国行 12 GiB 小米平板 6S Pro 12.4（`sheng`），macOS 27.3（`26C5035r`）。

| 症状 | 修复 | 结果 |
| --- | --- | --- |
| Safari、Clash Verge 和棋盘游戏一打开就闪退 | 只对 CGL 渲染器补充兼容的 GPU 能力响应。 | 三款应用均通过启动测试，CGL 渲染器枚举和 Metal 拷贝回读也通过。 |
| 修完 CGL 后，「照片」仍在打开时闪退 | 仅对「照片」的 Tungsten 显示层，将不支持的扩展范围像素格式回退到 SDR。 | 「照片」打开时不再因扩展范围格式闪退。 |
| 用「预览」打开桌面截图，短暂显示模糊画面后变黑 | 用 Core Image 内置的透明度限制替代失败的旧着色器路径。 | 截图可正常显示，也可打开普通 PNG、透明 PNG 和 JPEG。 |
| iPhone 在隔空投送里看不到平板 | 修正 Wi‑Fi 点对点请求的路由，使 AWDL 直连正常启用。 | iPhone 能发现平板并向平板传文件。 |
| 「天气」加载动态背景时闪退 | 仅让「天气」背景图层回退到显卡支持的 SDR 像素格式。 | 「天气」可正常打开并显示，不再闪退。 |
| App Store / Apple ID | 配合 FairPlay 与 `vmm-hide` 进程过滤支持。 | App Store 可正常登录、下载并安装应用。 |

## 已知问题

| 问题 | 当前状态 |
| --- | --- |
| 微信输入法 | **未修复。** 补齐输入源登记仍不能解决日常使用中的问题；微信输入法弹出或更新候选窗会触发 `WindowServer` `display 1` 约 6 秒的显示 fence 超时导致全局卡顿。 |
| Apps 网格不显示第三方应用 | **未修复。** 第三方应用可以通过 Spotlight 搜到，但仍可能不显示在 Apps 网格。 |
| 系统睡眠与唤醒 | 当前配置下系统睡眠不可用。熄屏待机不等于系统睡眠。 |
| 隔空投送首次配对 | 首次配对可能卡在验证码确认。反向传输尚未验证。 |
| iPhone 镜像 | 尚未验证；不是隔空投送，也不是隔空播放。 |

详见[构建与验证记录](integration/macos27/README.md)和[已知问题详单](docs/macos27-known-issues.zh-CN.md)。

## 本分支的改动

| 子系统 | 改动 |
| --- | --- |
| 内存 | 将12GiB机型的高地址内存窗口扩展到10GiB。[配套UEFI修复](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77)保留访问时会触发异常的地址范围。一台12GiB平板报告了11.408GiB可用内存。 |
| 触摸屏 | 集成Novatek触控的共模干扰防护和HID抬手事件重试。屏幕从待机唤醒时会检查触控控制器。 |
| 焦点触控笔 | 合入[上游PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163)，为小米焦点触控笔M80p提供磁吸配对、BLE压感和按键输入，以及macOS状态应用。平板报告了非零压感，用户确认触控笔可以输入。详见[触控笔指南](scripts/pen/README.md)。 |
| 键盘盖 | 合入[上游PR #179](https://github.com/UniXNU/UniXNU-sheng/pull/179)，提供原生 `AppleMultitouchTrackpadHIDEventDriver`（`AppleTopCaseDriverV2`）和 `AppleMultitouchDevice` 多点触控板支持，并保留首轮认证请求合并修复。 |
| 音频 | 合入[上游PR #182](https://github.com/UniXNU/UniXNU-sheng/pull/182)，提供低延迟 CoreAudio 音频服务与 HAL 插件（默认 `Speaker` 48 kHz 双声道输出 / 单声道输入）。 |
| 电源与显示 | 合入[上游PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183)的显示待机、PSCI 深度睡眠增量与 Wi‑Fi M3 准备，并配套集成 `UniXNU` #372–#373、`AdrenoMetal` #87–#90、`ArmCpu` #10–#11 与 `Ath12kWifi` #20 上游补丁。 |

启动镜像必须与已安装的macOS根卷及其Data种子配套。请使用匹配的UEFI和你自己的构建输入。设备专用镜像包含平台种子，保存在此公开分支之外。[移植记录](porting.toml)列出了各子系统的证据和测试范围。

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `porting.toml` | 子系统的输入、发现、证据和验收标准 |
| `board.toml` | 设备配置和组件选择 |
| `feeds.toml` | 固定版本的SoC源码 |
| `configs/sheng_defconfig` | 设备内核设置 |
| `dts/sheng.dts` | 内存、CPU选择和外设配置 |
| `patches/xnu/series` | 板级补丁 |
| `proprietary-files.txt` | 固件输入路径 |
| `package/` | 设备策略、显示、输入和诊断 |
| `scripts/` | 设备构建与检查工具 |

`Adreno740`和`AdrenoMetal`实现GPU支持。共享的GMU、命令数据库和GPU SMMU操作位于SoC仓库的`Sm8550Platform`组件中。`sheng`提供GPU资源投票、签名的ZAP固件、预留内存和显示集成。GPU初始化使用已准备好的平台构建产物。硬件DTS包含GPU资源，ADT使用`unixnu,adt-name`导出节点。

`ShengUfs`包含设备的存储和持久化策略。`ShengHidInput`和`ShengNovatekTouch`负责输入集成。`QcomGeniSpi`提供共享SPI控制器接口。`Ath12kWifi`通过板级PCIe、MSI、DMA及网络接口提供Wi-Fi协议栈。载荷卷大小为208MiB。设备选择sRGB显示属性并请求120Hz显示时序。

## 技术资料

[移植记录](porting.toml)介绍本分支涉及的硬件、子系统配置和测试结果。[上游设备页面](https://unixnu.com/devices/sheng)汇总了`sheng`的支持情况。

## 构建

macOS 27.3 的锁定版本、Ubuntu 构建、临时启动与安全更新步骤见
[MacSheng 构建部署 Skill](skills/build-deploy-macsheng/SKILL.md)。
优先用 GitHub Actions；构建、临时启动和正式刷入分别验收。

在本设备仓库中执行一条命令即可完成依赖准备、构建前检查、补丁应用、内核编译、打包、固件构建、载荷与启动镜像生成，以及清单生成。下面的示例选择 iPadOS；构建 macOS 请用上面的 Skill。

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 27 --uefi ../uefi-sheng
```

- 固件输入来自`board.toml`的`[firmware.image]`固定的官方Fastboot归档。构建前检查会使用并发HTTP分段请求下载归档，只保留移植所需的输入，随后删除归档，并在固件仓库的检出目录中生成固件卷构建所需的`Binaries/sheng`模块。提取出的固件不存入任何仓库。
- `UNIXNU_UNIQUE_CHIP_ID`是设备的平台种子，由8位十六进制数字组成。它会嵌入镜像，不存入任何仓库。
- 内核缓存、信任缓存和系统卷来自系统配置固定的IPSW。生成的GPU头文件来自系统配置固定的源码。
- 构建产物位于UniXNU检出目录下的`out/sheng/<profile>/<config>/`，包括`boot/boot.img`、`payload/payload.img`、`kernel/kernel.macho`和`package.manifest.json`。
- `--check`在依赖准备、构建前检查及补丁应用后停止。若源码已在本地固定版本，`--no-deps`可跳过获取源码。

有关固定构建步骤、`board.toml`配置项和构建过程中的验证，请参阅[打包脚本](https://unixnu.com/porting/packaging)页面。
