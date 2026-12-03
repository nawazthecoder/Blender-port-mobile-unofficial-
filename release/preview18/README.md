# Blender 5.3.0 Android Preview 18

Revision 18 adds compact native Blender controls and keeps revision 17's
Shading workspace compatibility changes.

Open **Edit > Preferences > Interface > Display** to choose **Desktop**
(100%, default), **Balanced** (115%) or **Touch** (140%). The **UI Scale**
slider accepts 50–150%. With Auto-Save Preferences enabled, Blender saves
the choice shortly after editing. With auto-save disabled, use **Save
Preferences**. The scale applies to the interface while the default Android
surface continues rendering at native resolution.

**Install alongside revision 17.** The launcher label is **Blender Preview 18**
and its package ID is `org.blender.androidport.preview18`. Each standalone
preview has its own app preferences. Project files in shared storage can be
opened from either preview. The revision 18 shared log folder is
`Download/BlenderPreview18` when writable.

The revision 17 signing key was discarded after that release. Revision 18
uses a new private key for its independent package. The runner deletes the
key after signing and publishes its certificate fingerprint. This APK can be
reinstalled as signed. A future in-place update would require the same key.

## Verification

Publication requires the full native ARM64 build, regression tests for the
scale and earlier Vulkan, Shading and virtual mouse changes, the APK package
audit, and verification of the signing certificate. The verification archive
contains the corresponding GPL-2.0-or-later source patch, lock, licenses and
audit results.

Android device testing is pending, including the Redmi 13C 5G check for
workspace responsiveness, cursor alignment, menu fit and scale persistence.
See the [device checklist](../../docs/ANDROID_UI_SCALING.md).

Unofficial Blender port. Released independently of the Blender Foundation.
