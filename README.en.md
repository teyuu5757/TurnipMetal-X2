<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
<div align="center">

# TurnipMetal-X2

**Apple's Metal, running natively on the Snapdragon X2 Elite**

[TurnipMetal](https://github.com/yzddmr6/TurnipMetal) for the Adreno X2-85: user-space driver, shader compiler and the core of the kernel driver.<br>
The system loads it like any other GPU. The desktop and applications run unchanged.

![Metal](https://img.shields.io/badge/Metal-3%20%7C%204-lightgrey) ![GPU](https://img.shields.io/badge/GPU-Adreno%20X2--85-red) ![tests](https://img.shields.io/badge/conformance-334%20passed%20%C2%B7%2026%20skipped-brightgreen) [![license](https://img.shields.io/badge/license-BSD--2--Clause--Patent-blue)](LICENSE)

[Differences from upstream](#differences-from-upstream) · [Status](#status) · [Performance](#performance) · [Known limits](#known-limits) · [Using it](#using-it) · [Building](#building) · [中文](README.md)

</div>

> [!NOTE]
> The shaders this repository compiles are for the Adreno X2-85 alone. For the Snapdragon 8 Elite (Adreno 830) use [upstream](https://github.com/yzddmr6/TurnipMetal).
>
> The driver's design and nearly all of its code are upstream's. What is here is only what the X2-85 needed, on top of upstream's `9800a18`.

## Differences from upstream

| Change | Why |
| --- | --- |
| Shaders are compiled for `0x44070031` (X2-85) | Upstream's are for the Adreno 830, and the driver takes only a GPU with the same number |
| The screen's pictures are plain rows, without Qualcomm's framebuffer compression | Our display driver copies pictures row by row and does not know that compression |
| The bundle may be installed outside the system volume | The system volume stays as it is. The compiler service loads code from `/System/Library` only, so a second copy goes into its cache directory |
| The kernel core takes a surface from inside the kernel (`adoptSurface`) | A display driver can have the GPU copy WindowServer's frame, behind the jobs that draw it |
| The kernel core says who has the GPU (`busyWith`, `served`) | To find out why a frame took long |
| Builds and tests directly on a Mac (`tools/build-mac`) | Upstream builds in a Linux container |
| In the tests, a lock that was never made is an error | On a device this resets the machine, and the tests did not notice |

Each is a commit of its own, with its reasons in the message.

## Status

✅ supported　🟡 partially supported　⬜ not tested on the X2-85 yet　❌ not supported

| GPU | Chip | Device | Status |
| --- | --- | --- | --- |
| Adreno X2-85 (3 slices) | Snapdragon X2 Elite (X2E-78-100) | Surface Pro 13-inch, 12th Edition, macOS 27.3 | 🟡 desktop and applications work, port in progress |

Of the 360 cases of upstream's conformance program, 334 pass on the device, 26 are skipped as not supported and none fails.

| Area | Status | Notes |
| --- | :---: | --- |
| Rendering, mesh shaders | ✅ | Tessellation, multisampling, programmable blending, raster order groups, rasterization rate maps and more. The vertex format `floatRGB9E5` is not supported |
| Tile shaders and imageblocks | 🟡 | One sample a pixel, as upstream |
| GPU-driven rendering, compute | ✅ | Indirect command buffers, 64-bit atomics, function pointers, dynamic libraries |
| Resources | ✅ | Sparse buffers and textures, heaps, events and surfaces shared between processes |
| Metal 4 | ✅ | All but ray tracing |
| Ray tracing | ❌ | Our kernel does not report it yet, which skips 25 cases. The hardware has it |
| OpenGL, OpenCL, PyTorch, MLX, llama.cpp | ⬜ | Supported by upstream on the Adreno 830 |

[Architecture](docs/ARCHITECTURE.md#not-supported) has the exact limits of each area.

## Performance

Surface Pro 13-inch, 12th Edition, macOS 27.3, 120 Hz display, GPU at up to 1350 MHz:

| Measurement | Result |
| --- | ---: |
| Dragging a window for 15 seconds, average | 119.7 fps |
| the same, slowest 1% of frames | 106.2 fps |
| the same, 95% of frames within | 8.7 ms |
| Submitting a job and waiting for it (`metal-bench submits`, median) | 28 µs |

- The dragging figures are the second of two runs in one start. The first averaged 119.5 fps, with 87.7 fps for the slowest 1%.
- Submitting took 28 µs in both runs. The GPU's clock was not held still, so this does not compare directly with upstream's figure from a tablet.
- MotionMark and machine learning frameworks have not been measured.

## Known limits

- **All jobs share one command ring.** Upstream uses four, so that the desktop can interrupt other programs. On our X2-85, 41 registers are 0 after a switch of rings and everything drawn from then on is empty; why is not known. So the hardware driver stays on one ring, and while another program keeps the GPU busy the desktop stands still until that is done.
- **The screen's pictures are not compressed**, which costs some memory bandwidth.
- **The system still shows the name "Adreno 830".** It is written in upstream's code and has not been changed yet.

## Using it

This repository is the Metal driver and the scheduling core for the kernel. It does not work by itself: a hardware driver has to power the GPU, load its firmware, set up the SMMU and the command rings, and implement [`kernel/GpuHardware.h`](kernel/GpuHardware.h). Ours is not public yet; the [porting guide](docs/PORTING.md) says how to write one. The kernel has to report the chip number `0x44070031`.

The bundle goes to two places:

1. `/Library/GPUBundles/`, where Metal loads it, under the name in the accelerator service's `MetalPluginName`;
2. `/System/Library/Caches/TurnipMetal.bundle`, where the system's compiler service loads the shader compiler.

Both have to come from the same build.

## Building

On a Mac with Apple silicon and Xcode:

```bash
tools/build-mac                 # makes build/TurnipMetal.bundle
tools/build-mac --test          # the tests that need no device
```

[Building](docs/BUILDING.md#on-a-mac) lists the tools it needs. Upstream's `tools/build`, which builds in a Linux container, is still here, but we have not built this repository with it.

## Architecture

The same as upstream's: shaders go from Metal's intermediate code (AIR) straight to Adreno machine code, without SPIR-V or Vulkan; command streams and hardware details come from Mesa's Turnip and ir3.

| Directory | Responsibility |
| --- | --- |
| `gpu_abi.h`, `shader_abi.h` | The two interfaces: user space and kernel, compiler and driver |
| `driver/` | Metal's objects: resources, encoders, pipelines, barriers |
| `backend/` | Turns what is to be drawn into Adreno commands |
| `compiler/` | Compiles shaders |
| `mesa/` | Patches to Mesa |
| `kernel/` | Memory, timelines, scheduling; `GpuHardware.h` states what it needs of the hardware |

[Architecture](docs/ARCHITECTURE.md) has the design and measurements. That page is upstream's, and its figures come from an Adreno 830 tablet.

## Contributing

Problems and changes that concern the X2-85 belong here, all others go to [upstream](https://github.com/yzddmr6/TurnipMetal). [Contributing](CONTRIBUTING.md) has the rules.

## Acknowledgements

- yzddmr6, the author of [TurnipMetal](https://github.com/yzddmr6/TurnipMetal), and its contributors: the driver itself;
- [Mesa](https://mesa3d.org/) and freedreno: Turnip and ir3;
- [LLVM](https://llvm.org/), which reads Metal's intermediate code;
- [AetherMetal](https://github.com/AristraHane/AetherMetal): the steps for building on a Mac;
- [ArmSmmu4K](https://github.com/UniXNU/ArmSmmu4K) by UniXNU, [Adreno830](https://github.com/Shad0w23333/Adreno830) by Shad0w23333, and Leo Zhang, HuJK, Thxsry and Snapintosh.

[NOTICE](NOTICE) has the full list.

## License

[BSD-2-Clause-Patent](LICENSE). `kernel/` and the patches to Mesa are MIT; the SPDX line of each file decides.

Not affiliated with Apple, Qualcomm, Microsoft, the Mesa project or upstream TurnipMetal. Metal, macOS and iOS are trademarks of Apple Inc.; Adreno and Snapdragon are trademarks of Qualcomm; Surface is a trademark of Microsoft.
