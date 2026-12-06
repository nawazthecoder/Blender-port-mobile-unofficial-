# Unofficial Blender 5.3.0 for Android

Android ARM64 port of the official **Blender 5.3.0 stable** source, using the
unofficial simfeo Android backend and the phone controls/fixes developed here.
Not affiliated with the Blender Foundation.

**Status: experimental Android port, revision 19 source (5.3.0-android.19).**

Revision 19 moves runtime preparation off the Android UI thread and removes
idle waits before active redraws. It also adds an Android-only rendered
viewport resolution setting. The diagnostic Preview 19 build enables all
Blender log categories by default and writes detailed render/GPU/Vulkan
messages to `blender-startup.log`. See [performance preview](docs/ANDROID_PERFORMANCE.md)
and [Android troubleshooting](docs/ANDROID_TROUBLESHOOTING.md).

Revision 18 makes the native Blender interface compact by default. In
**Edit > Preferences > Interface > Display**, choose **Desktop**, **Balanced**
or **Touch**, or set a custom scale from **50% to 150%**. The setting saves with
Blender preferences. See [interface scaling](docs/ANDROID_UI_SCALING.md).

Revision 17's Shading entry policy starts eligible Mali and low-memory
devices in Solid mode, disables automatic node previews and the viewport
compositor, and gives a restart notice for confirmed Vulkan frame-acquisition
device loss. The Redmi 13C 5G retest of revision 17 reported the Shading
freeze was resolved. Revision 19 retains the policy and needs its own phone
retest. See [graphics stability](docs/GRAPHICS_STABILITY.md).

The new source lock uses official tag `v5.3.0`, commit
`02f0899d78e374b63e7181d9061e1f7ab03419cc`. Blender's release/file-format metadata
is preserved. The Android patch is rebased onto that source; the version is not
changed by relabelling an older editor. See the
[official release](https://www.blender.org/releases/5-3/) and
[upgrade notes](docs/UPGRADE_5_3.md).

The full build includes EEVEE, Cycles CPU, Python, sculpting, animation,
Geometry Nodes, USD, Alembic, OpenVDB, FFmpeg and simulation. The upgrade adds
Android builds of Jolt physics, OpenTimelineIO and KTX texture dependencies from
the exact versions/checksums in Blender's source. GPU-specific desktop features
such as CUDA, OptiX and DLSS are disabled on Android. Jolt uses its CPU backend.

The virtual mouse stays above menus. It supports single-tap left click,
double-tap right click, two-finger middle drag and three-finger scrolling.
See [controls](docs/VIRTUAL_MOUSE.md). Shader cache validation, bounded shader
compilation, Vulkan frame recovery and previous-session crash diagnostics are
retained and adapted to 5.3's Vulkan resource tracking and Volk dispatch.

## Build

Use **Actions → Build Blender 5.3.0 Full Android Editor**. The workflow checks out
the locked stable commit, validates/applies the patch, fetches pinned host and
Android libraries, builds the new Android dependencies, then compiles the full
native editor. Download `blender-5.3.0-preview19-verified` from a successful run.
The workflow preserves logs and build progress after failures. For an update
to the legacy package, its original certificate is required.

To prepare source locally:

```bash
git clone --depth 1 --branch v5.3.0 https://github.com/blender/blender.git blender-source
python3 scripts/prepare_stable_android.py blender-source
cd blender-source
bash ../scripts/fetch_native_dependencies.sh
python3 build_files/android/build.py full
```

The SDK/NDK and host compiler must be installed as configured in the workflow.
The full build requires NDK 30.0.16248370, API 31+, Vulkan headers 1.4.341 and a
Linux x86-64 build host. The generated APK targets Android ARM64.

## Installation and verification

**Blender Preview 19** uses package `org.blender.androidport.preview19` and
installs alongside Preview 18. Each preview has a separate signing certificate
and private preferences. The revision 18 package remains available on
[GitHub Releases](https://github.com/nawazthecoder/Blender-port-mobile-unofficial-/releases).

A successful package audit checks native ARM64 ELF dependencies, runtime/LFS
assets, package identity and the signing certificate. Phone verification of
rendering, Shading, input and preferences is tracked separately. See the
[device checklist](docs/ANDROID_PERFORMANCE.md#verify-on-a-phone).

Blender and these Android modifications are GPL-2.0-or-later. CI includes the
corresponding source patch, source lock and license files with validated APKs.

The Preview 19 diagnostic patch checksum is pinned in `config/blender-android.json`; CI verifies it before preparing the Android build.
