# Android performance preview

Revision 19 is a full Blender 5.3.0 ARM64 build with the revision 18 interface
scale and the revision 17 Shading compatibility path. Download the
`blender-5.3.0-preview19-verified` artifact from a successful **Build Blender
5.3.0 Full Android Editor** run. The standalone app is **Blender Preview 19**
(`org.blender.androidport.preview19`). It installs alongside revision 18 and
stores its own preferences. The build uses a private signing key for this
artifact and includes its certificate fingerprint, APK checksum, and source.

## Viewport quality

In **Edit > Preferences > Viewport > Quality**, set **Rendered Preview
Resolution**. This applies to Material Preview and Rendered previews when the
scene's preview pixel size is Automatic. A scene's explicit pixel size takes
priority.

| Setting | Interactive rendered preview |
| --- | --- |
| Automatic | Half-resolution below 6 GiB of reported RAM, full on roomier devices |
| Full | One shaded pixel per viewport pixel |
| Half | Half the width and height, or one quarter of the shaded pixels |
| Quarter | One quarter of the width and height, or one sixteenth of the shaded pixels |

Half and Quarter can look softer during playback, navigation, and early
sampling. The per-pixel cost and time to convergence depend on the scene.
The swapchain, editor text and controls, and final render resolution are
independent of this setting. The Workbench viewport also starts with
**Single Pass Anti-Aliasing** on a clean Android profile. Higher sample
counts remain available under **Viewport Anti-Aliasing**.

## Startup and event processing

The runtime installer buffers APK-asset reads and prepares the system files
on an Android worker thread. A progress indicator covers first setup. The
editor waits for a complete runtime and a resumed Activity with a surface.
A warm start reuses the stamped runtime, and a failed extraction can be
retried without removing the previous working copy. Opening a project from
an Android file manager resolves its path or copies it on the worker.

The native loop handles input, timers, and drawing before waiting for more
work. Waiting is bounded by the next window timer. Java keyboard and file
events wake the loop directly. The idle budget is up to 16 ms in the
foreground and 100 ms when the surface is paused. Detailed Blender logging
can be enabled with `--log *` in `blender_args.txt`. Startup timings and
Android/Vulkan diagnostics still appear in logcat.

## Verify on a phone

The host regressions check the runtime archive installer, malformed archive
retry, startup gating, poll deadlines, and viewport resolution selection for
different memory tiers. ARM64 CI compiles the full editor and verifies the
package identity, signature, native dependencies, and runtime assets.

On the Redmi 13C 5G, compare the two previews using the same project, interface
scale, power mode, and starting temperature. Measure a fresh setup separately
from a force-stopped launch with its runtime already installed. Android logcat
records `runtime installed in` / `runtime cached in` and `editor init_ms`.
Compare Solid playback and the same EEVEE preview with Full and Half at the
same frame range. Check Shading opens in Solid, and test touch, virtual mouse,
keyboard, and Android file-manager opening. Record playback FPS, PSS from
`adb shell dumpsys meminfo org.blender.androidport.preview19`, and whether
performance drops after sustained use. Device FPS, memory, and thermal
improvements need measurements on hardware.
