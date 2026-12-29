<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
# 构建

[English](BUILDING.md)

`tools/build` 在 x86_64 Linux 上编出签好名的驱动 `build/TurnipMetal.bundle`。

## 需要什么

- Python 3.11 或更新、Git、patch、tar、xz，以及当前用户可以使用的 Docker；
- 约 15 GB 磁盘空间；容器最多用 14 GB 内存；
- Xcode 26.1 的 macOS SDK。把 `Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/` 里的 `MacOSX26.1.sdk` 整个目录复制到 `inputs/`，保留其中的符号链接。Apple 的许可不允许我们转发它。

Mesa 和 LLVM 缺少时自动下载，版本见 [`pins/`](../pins)。编译器和 Apple 的链接器在容器镜像里，第一次构建时由 `tools/build` 按 [`tools/Dockerfile`](../tools/Dockerfile) 制作。

## 构建

```bash
tools/build
```

| 参数 | 含义 | 默认 |
| --- | --- | --- |
| `--output` | 驱动包和中间产物放在哪里 | `build/` |
| `--inputs` | SDK、下载的文件和编译缓存 | `inputs/` |
| `--sdk` | macOS SDK | `INPUTS/MacOSX26.1.sdk` |
| `--image` | 另一个含有 `tools/Dockerfile` 所列工具的镜像 | 按配方制作 |
| `--jobs` | 同时编译的任务数 | CPU 数 |
| `--programs` | 同时编译[测试](TESTING.zh-CN.md#在设备上)里的程序 | 否 |

依次有三步：

1. `tools/metal_backend.py` 给 Mesa 打上 `mesa/series` 的补丁，把 `backend/` 放进去，编出两个静态库：`libadreno.a` 是不带着色器编译器的 Turnip，`libturnip.a` 只有着色器编译器。Turnip 自带的着色器先由同一个编译器的本机版本编好；
2. `tools/metal_compiler.py` 用 `compiler/`、`libturnip.a` 和 LLVM 读取位码的部分编出插件，供系统的编译服务加载；
3. `tools/metal_driver.py` 编译 `driver/`，链接 `libadreno.a`，把插件放进驱动包，两者都签名。

再次构建只重做改动涉及的部分。删掉 `build/` 后重来也比第一次快，因为编译结果留在 `inputs/compile-cache`。

## 在 Mac 上

`tools/build-mac` 在 Apple 芯片的 Mac 上做同样的事，不用容器。需要：

- Xcode，以及 macOS 26 的 SDK（`MacOSX26.*.sdk`，在 Xcode 或命令行工具里；也可以用 `--sdk` 指定）；
- `PATH` 里有 Python 3.11 或更新、meson、ninja 和 cmake，Python 里装有 mako。例如：

```bash
python3 -m venv build/venv && build/venv/bin/pip install meson ninja cmake mako
PATH="$PWD/build/venv/bin:$PATH" tools/build-mac
```

参数 `--output`、`--inputs`、`--sdk`、`--jobs` 和 `--programs` 与 `tools/build` 相同。`tools/build-mac --test [名字...]` 运行 [`tools/test`](TESTING.zh-CN.md)。

苹果自带的 bison 是 2.3，比 Mesa 需要的旧；`PATH` 里没有更新的 bison 时，由 `tools/mac/bison23.py` 改写 Mesa 的两份语法文件。编出的字节和 Linux 上的不同，因为编译器不同。

## 产物

- `build/TurnipMetal.bundle`；
- `build/programs/`（带 `--programs` 时）：`metal-conformance`、`metal-bench` 和 `metal-rays`；
- `build/TurnipMetal.json`：TurnipMetal 和 Mesa 的提交、LLVM 的版本、着色器编译器认识的芯片、内核接口的版本，以及驱动包里每个文件的 SHA-256。

提交、SDK 和镜像相同，编出的字节就相同，与仓库和 `build/` 放在哪里无关。

## 离线构建

把 [`pins/metal-compiler.lock.toml`](../pins/metal-compiler.lock.toml) 所列的三个源码包按下载地址里的文件名放进 `inputs/`；把含有 [`pins/mesa.lock.toml`](../pins/mesa.lock.toml) 所列提交的 Mesa 仓库放到 `inputs/git/mesa`。
