<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
# Building

[中文](BUILDING.zh-CN.md)

`tools/build` makes `build/TurnipMetal.bundle`, the signed driver, on x86_64 Linux.

## What it takes

- Python 3.11 or later, Git, patch, tar, xz and Docker, which your account may use;
- about 15 GB of disk space, and 14 GB of memory for the container;
- the macOS SDK of Xcode 26.1. Copy the directory `MacOSX26.1.sdk`, which is in `Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/`, to `inputs/`, with its symbolic links. Apple's licence does not let us pass it on.

Mesa and LLVM are fetched when they are missing, at the versions in [`pins/`](../pins). The compilers and Apple's linker are in a container image that `tools/build` makes from [`tools/Dockerfile`](../tools/Dockerfile) the first time.

## Building

```bash
tools/build
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--output` | where the bundle and everything between goes | `build/` |
| `--inputs` | the SDK, downloads and the compile cache | `inputs/` |
| `--sdk` | the macOS SDK | `INPUTS/MacOSX26.1.sdk` |
| `--image` | another container image with the tools of `tools/Dockerfile` | made from it |
| `--jobs` | compile jobs at a time | the number of CPUs |
| `--programs` | also builds the programs of [Testing](TESTING.md#on-a-device) | off |

Three stages run one after the other:

1. `tools/metal_backend.py` applies `mesa/series` to Mesa, puts `backend/` into it and builds two static libraries: `libadreno.a`, Turnip without its shader compiler, and `libturnip.a`, the shader compiler alone. Turnip's own shaders are compiled first, by the same compiler built for the host;
2. `tools/metal_compiler.py` builds the plug-in for the system's compiler service from `compiler/`, `libturnip.a` and the part of LLVM that reads bitcode;
3. `tools/metal_driver.py` compiles `driver/`, links it with `libadreno.a`, puts the plug-in into the bundle and signs both.

The next build repeats only what a change touches. A deleted `build/` costs less than the first time, for `inputs/compile-cache` keeps the compiler's results.

## On a Mac

`tools/build-mac` does the same on a Mac with Apple silicon, without a container. It needs

- Xcode, and an SDK of macOS 26 (`MacOSX26.*.sdk`, in Xcode or the Command Line Tools; `--sdk` names another);
- Python 3.11 or later, meson, ninja and cmake on `PATH`, and mako in that Python. For example:

```bash
python3 -m venv build/venv && build/venv/bin/pip install meson ninja cmake mako
PATH="$PWD/build/venv/bin:$PATH" tools/build-mac
```

The options `--output`, `--inputs`, `--sdk`, `--jobs` and `--programs` are those of `tools/build`. `tools/build-mac --test [NAME...]` runs [`tools/test`](TESTING.md).

Apple's bison is 2.3, older than Mesa needs; where `PATH` has no newer one, `tools/mac/bison23.py` rewrites Mesa's two grammars for it. The bytes differ from those of the Linux build, because the compiler does.

## What comes out

- `build/TurnipMetal.bundle`;
- `build/programs/`, with `--programs`: `metal-conformance`, `metal-bench` and `metal-rays`;
- `build/TurnipMetal.json`: the commits of TurnipMetal and Mesa, the version of LLVM, the chips the shader compiler knows, the version of the kernel interface, and the SHA-256 of every file in the bundle.

The same commit, SDK and image give the same bytes, wherever the repository and `build/` are.

## Building offline

Put the three archives of [`pins/metal-compiler.lock.toml`](../pins/metal-compiler.lock.toml) into `inputs/` under the names in their URLs, and a clone of Mesa that has the commit of [`pins/mesa.lock.toml`](../pins/mesa.lock.toml) at `inputs/git/mesa`.
