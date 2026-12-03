# Native Blender Android status

The current target is official Blender **5.3.0 stable**, port revision **18**.
See the exact [source lock](../config/blender-android.json) and
[interface scaling](ANDROID_UI_SCALING.md). Revision 16 passed native checks,
then a phone retest reported a Shading ANR and another session logged Vulkan
device loss. Revision 17 avoids automatic heavy shading modes on Mali
and memory-constrained devices and adds a confirmed acquisition-loss restart
notice. The CPU fixtures, full ARM64 compilation and package audit passed in
[workflow 46922375680](https://github.com/nawazthecoder/Blender-port-mobile-unofficial-/actions/runs/46922375680).
The original update-certificate check failed because its signing key is unavailable.
The separately installable [Preview 17](../release/preview17/README.md) passed
its native build and package checks. The Redmi 13C 5G retest reported the
freeze was resolved. Revision 18 retains that code and adds native UI scale
presets, with device testing pending.

Use the full native editor workflow, which compiles libblender.so and packages
the real Python/scripts/assets payload. It does not use the historical diagnostic
launcher scaffold in android-app/. APK audits, signature and matching-update-key
checks must pass before release. Passing those checks does not establish that
every feature works on a phone.

The legacy package is `org.blender.androidport`. Revision 18 builds have
versionCode 5030018. The legacy app accepts an update signed with its original
certificate. The separately installable [Preview 18](../release/preview18/README.md)
uses `org.blender.androidport.preview18` with a private one-release key.
