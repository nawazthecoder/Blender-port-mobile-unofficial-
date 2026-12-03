#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Compile the prepared Blender DPI and Preferences functions with host doubles."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("--android-cxx", type=Path, help="Optional NDK AArch64 compiler")
args = parser.parse_args()
source = args.source / "source/blender"
window = (source / "windowmanager/intern/wm_window.cc").read_text()
userdef = (source / "makesrna/intern/rna_userdef.cc").read_text()
dpi = window[window.index("void WM_window_dpi_set_userdef("):
             window.index("float WM_window_dpi_get_scale(")]
dpi = dpi.replace("#ifdef __ANDROID__", "#ifdef TEST_ANDROID")
preferences = userdef[userdef.index("static int rna_userdef_android_ui_percent_get("):
                      userdef.index("#  endif\n\nstatic void rna_userdef_screen_update(")]

harness = r'''
#include "BKE_android_ui_scale.hh"
#include <cassert>
#include <cstdint>
#include <limits>

using namespace blender;
using namespace blender::bke::android_ui_scale;

constexpr int VIRTUAL_PIXEL_NATIVE = 0;
constexpr int VIRTUAL_PIXEL_DOUBLE = 1;
constexpr int USER_PREF_FLAG_SAVE = 1;
constexpr int G_FLAG_USERPREF_NO_SAVE_ON_EXIT = 2;

struct UserDef {
  short android_ui_scale = 0;
  float ui_scale = 1.0f;
  int dpi = 0, ui_line_width = 0, virtual_pixel = VIRTUAL_PIXEL_NATIVE;
  int widget_unit = 0, pref_flag = USER_PREF_FLAG_SAVE;
  float scale_factor = 0.0f, inv_scale_factor = 0.0f, pixelsize = 0.0f;
  struct { bool is_dirty = false; } runtime;
} U;
struct { int f = 0; } G;
struct PointerRNA { void *data; };
struct Main {};
struct Scene {};

struct GHOST_Rect {
  int w = 0, h = 0;
  int getWidth() const { return w; }
  int getHeight() const { return h; }
};
struct GHOST_IWindow {
  GHOST_Rect bounds{1600, 720};
  float dpi_hint = 160.0f, native_pixel_size = 1.0f;
  void getClientBounds(GHOST_Rect &out) const { out = bounds; }
  float getDPIHint() const { return dpi_hint; }
  float getNativePixelSize() const { return native_pixel_size; }
};
struct wmWindow {
  struct Runtime { GHOST_IWindow *ghostwin; } *runtime;
};

#define max_ff std::max
#define max_ii std::max
#define CLAMP(x, low, high) ((x) = std::clamp((x), (low), (high)))
template<typename T, typename... Args> bool ELEM(T value, Args... args)
{
  return ((value == args) || ...);
}
'''

android = r'''
using Timer = double (*)(uintptr_t, void *);
static Timer save_timer = nullptr;
static int redraws = 0, saves = 0, scheduled = 0;
static short persisted_scale = 0;

void rna_userdef_gpu_and_text_update(Main *, Scene *, PointerRNA *)
{
  ++redraws;
  U.runtime.is_dirty = true;
}
void rna_userdef_update(Main *main, Scene *scene, PointerRNA *ptr)
{
  rna_userdef_gpu_and_text_update(main, scene, ptr);
}
void BLI_timer_unregister(uintptr_t)
{
  save_timer = nullptr;
}
void BLI_timer_register(uintptr_t, Timer func, void *, void (*)(uintptr_t, void *),
                        double interval, bool persistent)
{
  assert(interval == 0.75 && persistent && !save_timer);
  save_timer = func;
  ++scheduled;
}
bool BKE_blendfile_userdef_write_all(void *)
{
  ++saves;
  persisted_scale = U.android_ui_scale;
  U.runtime.is_dirty = false;
  return true;
}
'''

main = r'''
int main()
{
  GHOST_IWindow ghost;
  wmWindow::Runtime runtime{&ghost};
  wmWindow window{&runtime};

#ifdef TEST_ANDROID
  U.ui_scale = 1.1f;  // A preference from before Android used its own UI scale.
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi == 65 && U.widget_unit == 18);

  PointerRNA prefs{&U};
  assert(rna_userdef_android_ui_preset_get(&prefs) == desktop_percent);
  assert(rna_userdef_android_ui_scale_get(&prefs) == 1.0f);
  ghost.dpi_hint = 450.0f;
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi == 65 && U.widget_unit == 18);
  ghost.bounds = {720, 1600};
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi == 65);

  rna_userdef_android_ui_preset_set(&prefs, balanced_percent);
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi > 65 && U.widget_unit > 18);
  const int balanced_dpi = U.dpi;
  rna_userdef_android_ui_update(nullptr, nullptr, &prefs);

  rna_userdef_android_ui_preset_set(&prefs, touch_percent);
  assert(rna_userdef_android_ui_preset_get(&prefs) == touch_percent);
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi > balanced_dpi);
  rna_userdef_android_ui_update(nullptr, nullptr, &prefs);
  assert(redraws == 2 && scheduled == 2 && saves == 0 && save_timer);
  assert(save_timer(0, nullptr) < 0.0 && saves == 1);
  BLI_timer_unregister(0);
  U = UserDef{};
  U.android_ui_scale = persisted_scale;
  assert(rna_userdef_android_ui_preset_get(&prefs) == touch_percent);

  U.pref_flag = 0;
  rna_userdef_android_ui_scale_set(&prefs, 0.85f);
  rna_userdef_android_ui_update(nullptr, nullptr, &prefs);
  assert(rna_userdef_android_ui_preset_get(&prefs) == 0 && U.android_ui_scale == 85);
  assert(!save_timer && saves == 1 && U.runtime.is_dirty);
  U.pref_flag = USER_PREF_FLAG_SAVE;
  G.f = G_FLAG_USERPREF_NO_SAVE_ON_EXIT;
  rna_userdef_android_ui_update(nullptr, nullptr, &prefs);
  assert(!save_timer);
  G.f = 0;
  rna_userdef_android_viewport_update(nullptr, nullptr, &prefs);
  assert(save_timer);

  rna_userdef_android_ui_scale_set(&prefs, -2.0f);
  assert(U.android_ui_scale == minimum_percent);
  rna_userdef_android_ui_scale_set(&prefs, 5.0f);
  assert(U.android_ui_scale == maximum_percent);
  rna_userdef_android_ui_scale_set(&prefs, std::numeric_limits<float>::quiet_NaN());
  assert(U.android_ui_scale == desktop_percent);
  assert(preference_percent(-1) == minimum_percent && preference_percent(32767) == maximum_percent);

  for (GHOST_Rect bounds : {GHOST_Rect{480, 320}, GHOST_Rect{1240, 700},
                            GHOST_Rect{2560, 1600}, GHOST_Rect{0, 0}}) {
    ghost.bounds = bounds;
    U.android_ui_scale = minimum_percent;
    WM_window_dpi_set_userdef(&window);
    const int min_dpi = U.dpi;
    assert(min_dpi >= 25 && U.pixelsize >= 1 && U.inv_scale_factor > 0.0f);
    U.android_ui_scale = maximum_percent;
    WM_window_dpi_set_userdef(&window);
    assert(U.dpi > min_dpi && U.dpi <= 130);
    assert(ghost.bounds.w == bounds.w && ghost.bounds.h == bounds.h);
    assert(ghost.native_pixel_size == 1.0f);
  }
#else
  ghost.dpi_hint = 96.0f;
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi == 72 && U.widget_unit == 20);
  ghost.native_pixel_size = 2.0f;
  WM_window_dpi_set_userdef(&window);
  assert(U.dpi == 144 && U.widget_unit == 40);
#endif
}
'''

with tempfile.TemporaryDirectory() as tmp:
    cpp = Path(tmp) / "ui_scale.cc"
    exe = Path(tmp) / "ui_scale"
    cpp.write_text(harness + dpi + "#ifdef TEST_ANDROID\n" + android + preferences +
                   "#endif\n" + main)
    flags = ["-std=c++20", "-O2", "-Wall", "-Wextra", "-Werror",
             "-I", str(source / "blenkernel"), str(cpp)]
    compiler = os.environ.get("CXX", "c++")
    for defines in ([], ["-DTEST_ANDROID"]):
        subprocess.run([compiler, *flags, *defines, "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
    if args.android_cxx:
        subprocess.run([str(args.android_cxx), *flags, "-DTEST_ANDROID",
                        "-c", "-o", str(exe.with_suffix(".o"))], check=True)

print("PASS: Android DPI sizing, preset and scale range, preference save policy, and desktop DPI")
