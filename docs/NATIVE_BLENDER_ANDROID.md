# Native Blender Android status

The current target is official Blender **5.3.0 stable**, port revision **17**.
See the exact [source lock](../config/blender-android.json) and
[graphics stability](GRAPHICS_STABILITY.md). Revision 16 passed native checks,
but the latest phone retest reported a Shading ANR and a separate session logged
Vulkan device loss. Revision 17 avoids automatic heavy shading modes on Mali
and memory-constrained devices and adds a confirmed acquisition-loss restart
notice. The CPU fixture passes; full native compilation, package/signature
checks and a physical-device retest are pending.

Use the full native editor workflow, which compiles libblender.so and packages
the real Python/scripts/assets payload. It does not use the historical diagnostic
launcher scaffold in android-app/. APK audits, signature and matching-update-key
checks must pass before release. Passing those checks does not establish that
every feature works on a phone.

The package is org.blender.androidport. VersionCode 5030017 updates the existing
app when signed with the retained certificate. Save projects before updating.
