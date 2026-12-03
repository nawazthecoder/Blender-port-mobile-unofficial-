# Native Blender Android status

The current target is official Blender **5.3.0 stable**, port revision **17**.
See the exact [source lock](../config/blender-android.json) and
[graphics stability](GRAPHICS_STABILITY.md). Revision 16 passed native checks,
but the latest phone retest reported a Shading ANR and a separate session logged
Vulkan device loss. Revision 17 avoids automatic heavy shading modes on Mali
and memory-constrained devices and adds a confirmed acquisition-loss restart
notice. The CPU fixtures, full ARM64 compilation and package audit passed in
[workflow 46922375680](https://github.com/nawazthecoder/Blender-port-mobile-unofficial-/actions/runs/46922375680).
The original update-certificate check failed because its signing key is unavailable.
A separately installable [Preview 17](../release/preview17/README.md) is prepared
through a distinct build/release workflow, with a one-release key and separate
package ID. Physical-device testing remains pending.

Use the full native editor workflow, which compiles libblender.so and packages
the real Python/scripts/assets payload. It does not use the historical diagnostic
launcher scaffold in android-app/. APK audits, signature and matching-update-key
checks must pass before release. Passing those checks does not establish that
every feature works on a phone.

The legacy package is org.blender.androidport; versionCode 5030017 can update
it only with the original certificate. Preview 17 instead uses
org.blender.androidport.preview17 and does not replace the existing app. Save
projects before installing or testing either build.
