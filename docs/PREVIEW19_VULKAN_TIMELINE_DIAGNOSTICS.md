# Preview 19 Vulkan timeline-wait diagnostics

## Evidence from the Redmi 13C 5G report

The December 7 startup log identifies the EEVEE final-render path and records
VK_ERROR_DEVICE_LOST while Blender waits for its Vulkan submission timeline.
The later frame-acquisition failure is consistent with the device already being
lost. The log does not identify whether the first trigger was a driver reset,
a GPU timeout, a shader/pipeline fault, or memory pressure.

The separate process-exit report belongs to a different PID and must not be
used to attribute the EEVEE render failure to Android low-memory termination.

## Patch 0023

The previous diagnostic message reported only the Vulkan result. Patch 0023
adds the timeline value to that error so the failed wait can be correlated with
the submission trace. When the wait returns VK_ERROR_DEVICE_LOST, it also
latches the device-lost state immediately. This allows the existing submission
drain from patch 0022 to stop later GPU work rather than waiting for a later
timeline-counter query to discover the same loss.

This is a targeted diagnostic and failure-propagation improvement. It does not
change EEVEE quality, render resolution, sample count, allocator budgets, or
GPU scheduling, and it is not a fix for the original Mali driver fault.

## Validation status

The patch is registered in config/blender-android.json with a SHA-256 lock.
It still requires the repository's Android patch-application checks, native
ARM64 build, APK audit, and then a real EEVEE final-render test on the Redmi
13C 5G. Until those pass, no APK should be described or published as fixed.
