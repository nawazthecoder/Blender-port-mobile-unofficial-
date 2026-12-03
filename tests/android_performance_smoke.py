#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check the Android looper and preview policy on the host, and compile the JNI glue with the NDK."""
import argparse
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("--ndk", type=Path)
args = parser.parse_args()
source = args.source
android_main = source / "intern/ghost/intern/GHOST_AndroidMain.cc"
native = android_main.read_text()
loop = native[native.index('extern "C" void android_main('):]
scene = (source / "source/blender/blenkernel/intern/scene.cc").read_text()
policy = scene[scene.index("int BKE_render_preview_pixel_size("):
               scene.index("/******************** multiview")]
policy = policy.replace("#ifdef __ANDROID__", "#ifdef TEST_ANDROID")

harness = r"""
#include "GHOST_AndroidPoll.hh"
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <mutex>
#include <optional>
#include <string>
#include <vector>

struct ALooper {};
struct android_app {
  bool destroyRequested = false;
  int activityState = 0;
  void *window = nullptr;
  ALooper *looper = nullptr;
  void (*onAppCmd)(android_app *, int32_t) = nullptr;
  int32_t (*onInputEvent)(android_app *, void *) = nullptr;
};
struct android_poll_source {
  void (*process)(android_app *, android_poll_source *);
};
static constexpr int APP_CMD_RESUME = 1;
static void *g_context = nullptr;
static bool g_blender_launched = false, g_window_has_focus = false;
static std::mutex g_event_mutex;
static ALooper *g_event_looper = nullptr;
static std::optional<std::string> g_launch_file;
static std::vector<std::string> g_open_files;
static int polls = 0, initializations = 0, shown = 0, frames = 0;
static std::vector<std::string> opened;
static void ghost_android_open_log(android_app *) {}
static void ghost_android_redirect_stdio() {}
static void ghost_android_tempdir_set(android_app *) {}
static int32_t on_input_event(android_app *, void *) { return 0; }
static void on_app_cmd(android_app *, int32_t) {}
static void GHOST_android_report_editor_ready() { ++shown; }
struct GHOST_SystemAndroid {
  static void setAndroidApp(android_app *) {}
  void handleOpenMainFile(const char *path) { opened.emplace_back(path); }
  void handleWindowFocus(bool) {}
};
static GHOST_SystemAndroid *android_system() {
  static GHOST_SystemAndroid system;
  return &system;
}
struct GHOST_ISystem {
  static GHOST_SystemAndroid *getSystem() { return android_system(); }
};
static void ghost_android_start_editor(android_app *app, const std::string &path) {
  assert(app->window && app->activityState == APP_CMD_RESUME && path == "initial.blend");
  g_context = app;
  g_blender_launched = true;
  ++initializations;
}
namespace blender {
int WM_main_loop_body(void *) {
  ++frames;
  return frames == 1 ? 0 : 16;
}
}
static void window_created(android_app *app, android_poll_source *) { app->window = app; }
static void activity_resumed(android_app *app, android_poll_source *) { app->activityState = APP_CMD_RESUME; }
static void activity_destroyed(android_app *app, android_poll_source *) { app->destroyRequested = true; }
static int ALooper_pollOnce(int timeout, void *, void *, void **data)
{
  static android_poll_source window{window_created}, resume{activity_resumed}, destroy{activity_destroyed};
  switch (polls++) {
    case 0: assert(timeout == 0); *data = &window; return 1;
    case 1: assert(timeout == 0); return -3;
    case 2:
      assert(timeout == -1 && !g_blender_launched);
      g_launch_file = "initial.blend";
      return -1;
    case 3:
      assert(timeout == -1 && !g_blender_launched);
      *data = &resume;
      return 1;
    case 4: assert(timeout == 0); return -3;
    case 5:
      assert(timeout == 0 && frames == 1);
      g_open_files.push_back("second.blend");
      return -1;
    case 6:
      assert(timeout == 16 && frames == 2);
      *data = &destroy;
      return 1;
    default: std::abort();
  }
}

struct RenderData { int preview_pixel_size = 0; };
struct UserDef { float pixelsize = 1.0f; int android_viewport_pixel_size = 0; } U;
template<typename T, typename... Args> bool ELEM(T value, Args... args) {
  return ((value == args) || ...);
}
#ifdef TEST_ANDROID
static int memory_gib;
static constexpr int _SC_PHYS_PAGES = 0, _SC_PAGE_SIZE = 1;
static long sysconf(int which) {
  return which == _SC_PAGE_SIZE ? 4096 : memory_gib * (1L << 18);
}
#endif
"""

main = r"""
int main(int argc, char **argv)
{
  using ghost::android::poll_timeout_ms;
  assert(poll_timeout_ms(16000, 0, false) == 16);
  assert(poll_timeout_ms(16000, 0.0156, false) == 1);
  assert(poll_timeout_ms(2000, 0.003, false) == 0);
  assert(poll_timeout_ms(16000, 0, true) == 0);
  assert(poll_timeout_ms(100000, 0, false) == 100);

  android_app app;
  ALooper looper;
  app.looper = &looper;
  android_main(&app);
  assert(initializations == 1 && shown == 1 && frames == 2);
  assert(opened == std::vector<std::string>{"second.blend"});
  assert(g_event_looper == nullptr && !g_launch_file);

  RenderData render;
#ifdef TEST_ANDROID
  assert(argc == 2);
  memory_gib = std::atoi(argv[1]);
  const int expected_pixel_size = memory_gib < 6 ? 2 : 1;
  assert(BKE_render_preview_pixel_size(&render) == expected_pixel_size);
  U.pixelsize = 3.0f;
  assert(BKE_render_preview_pixel_size(&render) == expected_pixel_size);
  U.android_viewport_pixel_size = 4;
  assert(BKE_render_preview_pixel_size(&render) == 4);
  U.android_viewport_pixel_size = 1;
  assert(BKE_render_preview_pixel_size(&render) == 1);
  U.android_viewport_pixel_size = 99;
  assert(BKE_render_preview_pixel_size(&render) == expected_pixel_size);
#else
  (void)argc;
  (void)argv;
  assert(BKE_render_preview_pixel_size(&render) == 1);
  U.pixelsize = 2.0f;
  assert(BKE_render_preview_pixel_size(&render) == 2);
#endif
  render.preview_pixel_size = 8;
  assert(BKE_render_preview_pixel_size(&render) == 8);
}
"""

with tempfile.TemporaryDirectory() as tmp:
    cpp = Path(tmp) / "android_performance.cc"
    exe = Path(tmp) / "android_performance"
    cpp.write_text(harness + loop + policy + main)
    flags = ["-std=c++20", "-Wall", "-Wextra", "-Werror", "-I", str(source / "intern/ghost")]
    subprocess.run(["c++", *flags, str(cpp), "-o", str(exe)], check=True)
    subprocess.run([exe], check=True)
    subprocess.run(["c++", *flags, "-DTEST_ANDROID", str(cpp), "-o", str(exe)], check=True)
    for ram_gib in ("0", "4", "6", "8"):
        subprocess.run([exe, ram_gib], check=True)
    if args.ndk is not None:
        ndk = args.ndk
        cxx = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android31-clang++"
        subprocess.run([cxx, *flags,
                        "-I", str(ndk / "sources/android/native_app_glue"),
                        "-I", str(source / "source/blender/blenlib"),
                        "-I", str(source / "intern/guardedalloc"),
                        "-I", str(source / "intern/atomic"),
                        "-c", android_main, "-o", Path(tmp) / "android_main.o"], check=True)

print("PASS: Android start gate, poll and redraw order, and rendered viewport resolution policy")
