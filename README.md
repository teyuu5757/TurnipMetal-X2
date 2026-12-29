<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
<div align="center">

# TurnipMetal-X2

**让 Apple 的 Metal 原生运行在骁龙 X2 Elite 上**

[TurnipMetal](https://github.com/yzddmr6/TurnipMetal) 的 Adreno X2-85 移植：用户态驱动、着色器编译器与内核调度核心。<br>
系统把它当作一块普通的 GPU 加载，桌面和应用无需改动。

![Metal](https://img.shields.io/badge/Metal-3%20%7C%204-lightgrey) ![GPU](https://img.shields.io/badge/GPU-Adreno%20X2--85-red) ![tests](https://img.shields.io/badge/conformance-334%20passed%20%C2%B7%2026%20skipped-brightgreen) [![license](https://img.shields.io/badge/license-BSD--2--Clause--Patent-blue)](LICENSE)

[和上游的区别](#和上游的区别) · [支持状态](#支持状态) · [性能](#性能) · [已知限制](#已知限制) · [使用](#使用) · [构建](#构建) · [English](README.en.md)

</div>

> [!NOTE]
> 这个仓库编译的着色器只面向 Adreno X2-85。骁龙 8 至尊版（Adreno 830）请用[上游](https://github.com/yzddmr6/TurnipMetal)。
>
> 驱动的设计和绝大部分代码来自上游。这里只有移植到 X2-85 所需的改动，基于上游的 `9800a18`。

## 和上游的区别

| 改动 | 原因 |
| --- | --- |
| 着色器面向 `0x44070031`（X2-85） | 上游面向 Adreno 830，驱动只接受编号相同的 GPU |
| 屏幕画面用普通的逐行排列，不用高通的帧缓冲压缩 | 我们的显示驱动按行拷贝画面，不认识这种压缩 |
| 驱动包可以装在系统卷以外 | 不必改动系统卷。编译服务只加载 `/System/Library` 里的代码，所以要在缓存目录里多放一份 |
| 内核核心可以接收内核里的画面（`adoptSurface`） | 让显示驱动把 WindowServer 的画面交给 GPU 拷贝，并排在绘制它的任务后面 |
| 内核核心能说出谁正占着 GPU（`busyWith`、`served`） | 查一帧为什么慢 |
| 能在 Mac 上直接编译和测试（`tools/build-mac`） | 上游在 Linux 容器里编译 |
| 测试用的锁没有初始化就会报错 | 真机上这会让整机复位，原来的测试发现不了 |

每一项是一个单独的提交，提交说明里写了依据。

## 支持状态

✅ 支持　🟡 部分支持　⬜ 还没有在 X2-85 上测过　❌ 不支持

| GPU | 芯片 | 设备 | 状态 |
| --- | --- | --- | --- |
| Adreno X2-85（3 个切片） | 骁龙 X2 Elite（X2E-78-100） | Surface Pro 13 英寸第 12 版，macOS 27.3 | 🟡 桌面和应用可用，移植中 |

上游的一致性程序共 360 项，在真机上 334 项通过，26 项因不支持而跳过，没有失败。

| 领域 | 状态 | 说明 |
| --- | :---: | --- |
| 渲染、网格着色器 | ✅ | 曲面细分、多重采样、可编程混合、光栅顺序组、可变光栅化率等。顶点格式 `floatRGB9E5` 不支持 |
| 瓦片着色器与 imageblock | 🟡 | 每像素一个采样，与上游相同 |
| GPU 驱动的渲染、计算 | ✅ | 间接命令缓冲、64 位原子操作、函数指针、动态库 |
| 资源 | ✅ | 稀疏缓冲与稀疏贴图、资源堆、跨进程共享的事件与表面 |
| Metal 4 | ✅ | 光线追踪以外的部分 |
| 光线追踪 | ❌ | 我们的内核还没有报告这个能力，25 项用例因此跳过。硬件本身支持 |
| OpenGL、OpenCL、PyTorch、MLX、llama.cpp | ⬜ | 上游在 Adreno 830 上支持 |

每一项的边界见[架构](docs/ARCHITECTURE.zh-CN.md#目前不支持)。

## 性能

Surface Pro 13 英寸第 12 版，macOS 27.3，屏幕 120 Hz，GPU 最高 1350 MHz：

| 项目 | 结果 |
| --- | ---: |
| 拖动窗口 15 秒，平均 | 119.7 帧/秒 |
| 同上，最慢的 1% | 106.2 帧/秒 |
| 同上，95% 的帧不超过 | 8.7 毫秒 |
| 提交一个任务并等它完成（`metal-bench submits`，中位数） | 28 µs |

- 拖窗是同一次开机里两轮测量的第二轮。第一轮平均 119.5 帧/秒，最慢的 1% 为 87.7 帧/秒。
- 提交延迟两轮都是 28 µs。测量时没有固定 GPU 频率，不能直接和上游在平板上的数字比较。
- 还没有测过 MotionMark 和机器学习框架。

## 已知限制

- **所有任务共用一个命令环。** 上游用四个环，让桌面能打断其他程序。在我们的 X2-85 上，切换命令环后有 41 个寄存器变成 0，之后画的内容全是空的，原因还不清楚。所以硬件驱动只用一个环：别的程序占满 GPU 时，桌面会停住，等它做完。
- **屏幕画面没有压缩**，会多占一些内存带宽。
- **系统里显示的名字仍是 “Adreno 830”。** 名字写在上游的代码里，还没有改。

## 使用

这个仓库是 Metal 驱动和内核里的调度核心，不能单独使用。还需要一个硬件驱动，负责给 GPU 上电、加载固件、配置 SMMU 和命令环，并实现 [`kernel/GpuHardware.h`](kernel/GpuHardware.h)。我们用的硬件驱动还没有公开，写法见[移植指南](docs/PORTING.zh-CN.md)；内核报告的芯片编号必须是 `0x44070031`。

驱动包要放在两个位置：

1. `/Library/GPUBundles/` 供 Metal 加载，名字与加速器服务的 `MetalPluginName` 相同；
2. `/System/Library/Caches/TurnipMetal.bundle` 供系统的编译服务加载着色器编译器。

两份必须来自同一次编译。

## 构建

在装有 Xcode 的 Apple 芯片 Mac 上：

```bash
tools/build-mac                 # 得到 build/TurnipMetal.bundle
tools/build-mac --test          # 不需要设备的测试
```

需要的工具见[构建](docs/BUILDING.zh-CN.md#在-mac-上)。上游在 Linux 容器里编译的 `tools/build` 仍然保留，但我们没有用它编译过这个仓库。

## 架构

与上游相同：着色器从 Metal 的中间码（AIR）直接编译为 Adreno 机器码，不经过 SPIR-V 或 Vulkan；命令生成和硬件细节来自 Mesa 的 Turnip 与 ir3。

| 目录 | 职责 |
| --- | --- |
| `gpu_abi.h`、`shader_abi.h` | 两份接口：用户态与内核、编译器与驱动 |
| `driver/` | Metal 对象：资源、编码器、管线、屏障 |
| `backend/` | 把要画的内容变成 Adreno 命令 |
| `compiler/` | 着色器编译 |
| `mesa/` | 对 Mesa 的补丁 |
| `kernel/` | 内存、时间线、调度；对硬件的要求写在 `GpuHardware.h` |

设计和实测见[架构](docs/ARCHITECTURE.zh-CN.md)。那一页由上游撰写，其中的数据来自 Adreno 830 平板。

## 参与

与 X2-85 有关的问题和改动请提到这里，其他改动请提给[上游](https://github.com/yzddmr6/TurnipMetal)。规则见[参与贡献](CONTRIBUTING.zh-CN.md)。

## 致谢

- [TurnipMetal](https://github.com/yzddmr6/TurnipMetal) 的作者 yzddmr6 和各位贡献者：这个驱动本身；
- [Mesa](https://mesa3d.org/) 与 freedreno：Turnip 和 ir3；
- [LLVM](https://llvm.org/)：读取 Metal 的中间码；
- [AetherMetal](https://github.com/AristraHane/AetherMetal)：在 Mac 上编译的步骤；
- UniXNU 的 [ArmSmmu4K](https://github.com/UniXNU/ArmSmmu4K)、Shad0w23333 的 [Adreno830](https://github.com/Shad0w23333/Adreno830)，以及 Leo Zhang、HuJK、Thxsry 和 Snapintosh。

完整清单见 [NOTICE](NOTICE)。

## 许可

[BSD-2-Clause-Patent](LICENSE)；`kernel/` 与 Mesa 补丁为 MIT，以各文件的 SPDX 标识为准。

本项目与 Apple、高通、微软、Mesa 项目和上游 TurnipMetal 无隶属关系。Metal、macOS 和 iOS 是 Apple Inc. 的商标，Adreno 和 Snapdragon 是 Qualcomm 的商标，Surface 是 Microsoft 的商标。
