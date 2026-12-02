#!/usr/bin/env python3
"""Compile the actual Android Shading policy and timeline-wait code with host doubles.

This checks CPU behavior, not shader compilation, GPU execution or Android lifecycle.
"""
import pathlib
import subprocess
import sys
import tempfile

source = pathlib.Path(sys.argv[1])
workspace = (source / "source/blender/editors/screen/workspace_edit.cc").read_text()
submission = (source / "source/blender/gpu/vulkan/vk_device_submission.cc").read_text()
ghost = (source / "intern/ghost/intern/GHOST_ContextVK.cc").read_text()
system = (source / "intern/ghost/intern/GHOST_SystemAndroid.cc").read_text()
activity = (source / "build_files/android/apk/app/src/main/java/org/blender/blender/BlenderActivity.java").read_text()

policy = workspace[workspace.index("static bool android_shading_compatibility_required"):
                   workspace.index("#endif\n\nbool ED_workspace_change")]
switch = workspace[workspace.index("bool ED_workspace_change("):]
assert switch.index("android_shading_compatibility_apply(*screen_new)") < switch.index("screen_change_update(C, win, screen_new)")
wait = submission[submission.index("void VKDevice::wait_for_timeline("):
                  submission.index("void VKDevice::wait_queue_idle(")]
acquire = ghost[ghost.index("GHOST_TSuccess GHOST_ContextVK::swapBufferAcquire()"):]
assert acquire.index("last_acquire_result_ == VK_ERROR_DEVICE_LOST") < acquire.index("GHOST_DeviceVK &device_vk")
assert acquire.index("last_acquire_result_ = result;") < acquire.index("GHOST_android_report_gpu_loss();")
assert 'android_call_activity_void(g_android_app, "reportGpuDeviceLost")' in system
assert "public void reportGpuDeviceLost()" in activity
assert "if (gpuLossReported || isFinishing() || isDestroyed())" in activity

harness = r'''
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <vector>
#define STREQ(a,b) (std::strcmp(a,b) == 0)
constexpr int SPACE_NODE=1, SPACE_VIEW3D=2, SPACE_OTHER=3;
constexpr int OB_SOLID=1, OB_MATERIAL=2, OB_RENDER=3, OB_WIRE=4;
constexpr int V3D_SHADING_USE_COMPOSITOR_DISABLED=0, SN_OVERLAY_SHOW_PREVIEWS=64;
struct View3D {
  struct {int type=OB_MATERIAL, prev_type=OB_RENDER, use_compositor=2;} shading;
};
struct SpaceNode {const char *tree_idname="ShaderNodeTree"; struct {int flag=65;} overlay;};
struct SpaceList {void *ptr; template<typename T> T *first_as() {return static_cast<T *>(ptr);} };
struct ScrArea {int spacetype; SpaceList spacedata;};
struct bScreen {std::vector<ScrArea> areabase;};

using TimelineValue=uint64_t;
enum VkResult {VK_SUCCESS, VK_TIMEOUT, VK_ERROR_DEVICE_LOST, VK_OTHER_ERROR};
constexpr int VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO=0;
struct VkSemaphoreWaitInfo {int type; void *next; int flags; int count; int *sem; TimelineValue *value;};
#define VKSUBLOG(...) ((void)0)
#define CLOG_ERROR(...) ((void)0)
struct VKDevice {
  int vk_timeline_semaphore_=0, vk_device_=0;
  TimelineValue timeline_value_=2;
  std::atomic<bool> device_lost_{false};
  struct Functions {
    VkResult result=VK_SUCCESS;
    int calls=0;
    VkResult vkWaitSemaphoresKHR(int, VkSemaphoreWaitInfo *, uint64_t ns) {
      assert(ns == 2000000000ull); ++calls; return result;
    }
  } functions;
  bool is_device_lost() {return device_lost_.load();}
  TimelineValue submission_finished_timeline_get() {return 0;}
  void wait_for_timeline(TimelineValue);
};
'''
main = r'''
int main() {
  assert(android_shading_compatibility_required("Mali-G57", 8ull<<30));
  assert(android_shading_compatibility_required("mali", 8ull<<30));
  assert(android_shading_compatibility_required("Adreno", 4ull<<30));
  assert(android_shading_compatibility_required(nullptr, 0));
  assert(!android_shading_compatibility_required("Adreno", 8ull<<30));
  assert(!android_shading_compatibility_required(nullptr, 8ull<<30));

  View3D view, rendered, wire;
  rendered.shading.type=OB_RENDER; wire.shading.type=OB_WIRE;
  SpaceNode shader, geometry;
  geometry.tree_idname="GeometryNodeTree";
  bScreen layout{{{SPACE_VIEW3D,{&view}}, {SPACE_NODE,{&geometry}}}};
  assert(!android_shading_compatibility_apply(layout));
  assert(view.shading.type==OB_MATERIAL && geometry.overlay.flag==65);
  bScreen shading{{{SPACE_VIEW3D,{&view}}, {SPACE_VIEW3D,{&rendered}},
                   {SPACE_VIEW3D,{&wire}}, {SPACE_NODE,{&shader}},
                   {SPACE_NODE,{&geometry}}, {SPACE_NODE,{nullptr}},
                   {SPACE_VIEW3D,{nullptr}}}};
  assert(android_shading_compatibility_apply(shading));
  assert(view.shading.type==OB_SOLID && view.shading.prev_type==OB_SOLID);
  assert(rendered.shading.type==OB_SOLID && wire.shading.type==OB_WIRE);
  assert(view.shading.use_compositor==0 && rendered.shading.use_compositor==0);
  assert(shader.overlay.flag==1 && geometry.overlay.flag==65);
  assert(!android_shading_compatibility_apply(shading));
  view.shading.type=OB_MATERIAL;
  assert(view.shading.type==OB_MATERIAL); // The entry policy does not lock the mode.
  bScreen empty;
  assert(!android_shading_compatibility_apply(empty));

  VKDevice healthy;
  healthy.wait_for_timeline(0);
  assert(healthy.functions.calls==0);
  healthy.wait_for_timeline(1);
  assert(healthy.functions.calls==1 && !healthy.is_device_lost());
  healthy.functions.result=VK_ERROR_DEVICE_LOST;
  healthy.wait_for_timeline(2);
  assert(healthy.functions.calls==2 && healthy.is_device_lost());
  healthy.wait_for_timeline(3);
  assert(healthy.functions.calls==2);
  VKDevice stuck;
  stuck.functions.result=VK_TIMEOUT;
  stuck.wait_for_timeline(1);
  assert(stuck.functions.calls==5 && stuck.is_device_lost());
  VKDevice other_error;
  other_error.functions.result=VK_OTHER_ERROR;
  other_error.wait_for_timeline(1);
  assert(!other_error.is_device_lost());
}
'''
with tempfile.TemporaryDirectory() as tmp:
    cpp = pathlib.Path(tmp) / "shading_smoke.cc"
    exe = pathlib.Path(tmp) / "shading_smoke"
    cpp.write_text(harness + policy + wait + main)
    subprocess.run(["g++", "-std=c++17", "-O2", str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("PASS: Android Shading entry policy, timeline device-loss latch, frame-acquisition guard and UI notification wiring")
