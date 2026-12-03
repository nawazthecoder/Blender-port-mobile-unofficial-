# Blender Android Preview 17 (experimental)

This is the full unofficial Blender 5.3.0 Android ARM64 editor with revision 17's Shading compatibility changes.

**Install alongside revision 16.** The original signing key is unavailable; this one-time preview uses a distinct Android package ID (`org.blender.androidport.preview17`) and newly generated private signing key. It does not update or replace `org.blender.androidport`. The launcher label is **Blender Preview 17**. App-private preferences/runtime are separate, and the shared log/output directory is `Download/BlenderPreview17` when writable. Shared project files remain accessible: save backups and avoid opening or saving the same project in both apps at once.

The preview key is intentionally not retained in public build caches or artifacts. This specific APK can be reinstalled, but future independently signed builds cannot update this package in place; a durable, privately managed signing identity is needed for a future update channel.

## Shading changes
- On Mali GPUs or Android devices with 4 GiB or less RAM (or unknown memory), entering a shader workspace starts its viewport in Solid mode instead of automatically starting Material Preview or Rendered.
- Live shader-node previews and viewport compositing are disabled on entry. Material editing and explicit Material Preview remain possible.
- Confirmed Vulkan device loss latches timeline failure, avoids repeated frame acquisition and requests an Android restart notice.

## Verification and limitations
- The source was prepared from the locked Blender 5.3.0 commit and Android patch series. The public APK is gated on the native ARM64 build, host regression fixtures, package audit, exact standalone package/version identity, and matching freshly generated signing certificate.
- These checks do not prove the Shading freeze is fixed on a physical Android device. Preview and Rendered modes can still trigger driver hangs; save your work before testing them.
- Install only the provided ARM64 APK. The source-and-verification ZIP contains the corresponding patch, source locks, licenses, APK SHA-256 and audit reports.
- Unofficial port; not affiliated with the Blender Foundation. GPL-2.0-or-later; corresponding source is available in this repository and the provenance archive.

## Test on a phone
1. Keep revision 16 installed; open Blender Preview 17 separately.
2. Open Shading with the default cube and check that the shader graph and Solid viewport remain responsive.
3. Save a test project before selecting Material Preview manually.
4. If the freeze or crash persists, reopen the preview and collect the fresh startup, previous-session and exit reports from the preview log directory (or the path shown at launch).
