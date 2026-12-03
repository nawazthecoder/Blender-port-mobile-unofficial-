# Android interface scaling

In **Edit > Preferences > Interface > Display**, select a preset or adjust
**UI Scale** from 50% to 150%. Desktop is the default.

| Preset | Scale | Use |
| --- | ---: | --- |
| Desktop | 100% | Compact menus, headers and toolbars. More space for editors. |
| Balanced | 115% | Larger labels and controls. |
| Touch | 140% | Larger targets for direct touch. |

The preset reads **Custom** when the slider is between preset values. With
**Auto-Save Preferences** enabled, the change saves to `userpref.blend` after
three quarters of a second without another scale edit. With auto-save
disabled, use **Save Preferences** in the Preferences header or menu.
Desktop is also the starting value for preference files saved before this
Android setting existed.

## Native behavior

Revision 17 used a 160 DPI hint for the interface and a default scale of 1.1,
giving Blender about 183% of its base desktop widget scale before integer
rounding. Revision 18 uses the short edge of the GHOST drawable to choose a
bounded baseline, then applies your percentage. At 1600 × 720, the default
widget unit is 18 pixels at the default line width. The existing workspace
layout, text anti-aliasing and menu scrolling apply to the smaller widgets.

The Android window manager applies the value to Blender's UI DPI, widget
units and font sizing. Text is rasterized at the selected size. Window,
Vulkan surface and viewport allocation still follow the native drawable.
The optional diagnostic render divisor and corresponding input conversion
are independent of UI scaling. Physical mouse, virtual mouse, touch gestures
and Android keyboard input follow their existing coordinate paths.

For add-ons, `bpy.context.preferences.view.ui_scale` retains its fractional
API, with Android's 0.50–1.50 range. `android_ui_scale` exposes integer
percentages, and `android_ui_preset` exposes the preset corresponding to the
current percentage. `preferences.system.ui_scale` still reports the
effective scale for drawing.

## Physical-device checklist

The automated fixture checks Android and desktop DPI calculations, the
three presets, the range, small and large drawables, rotation, and the
autosave policy with a test writer. The release workflow compiles Blender
for ARM64 and audits the packaged editor. The following checks require an
installed APK and a device.

1. Keep revision 17 installed. Open Preview 18 on the Redmi 13C 5G and
   check Desktop is selected on a clean launch.
2. In the Layout workspace, use the Timeline, Outliner, Properties and
   3D Viewport. In Shading, inspect the Shader Editor and verify the
   viewport enters in Solid mode and responds to input.
3. Try all three presets and 50% and 150%. Open menus near the edges and
   scroll long ones, move the virtual cursor onto a small control and
   select it, and test with the software keyboard and two-finger gestures.
4. Set a custom value such as 91%, wait a second, close the application and
   relaunch. Confirm the scale persists. Repeat with a different
   display size or Android display-density setting to check the layout fit.
5. If reporting a rendering or input issue, include the preset, scale,
   display resolution and the files from `Download/BlenderPreview18`.
