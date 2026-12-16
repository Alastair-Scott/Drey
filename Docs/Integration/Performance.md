# Windows graphics and pipeline preparation

On a fresh packaged profile Drey runs Unreal's CPU and GPU benchmark once. It scales the GPU score for output pixel count above 1080p, uses the slower CPU/GPU shadow tier and applies a VRAM ceiling. Nominal 4, 6 and 8 GiB adapters start at most at Low, Medium and High respectively. Above 1440p, 10 and 12 GiB cards also start at most at High. These are initial choices. The player can override them. Existing profiles with saved texture quality retain their settings. Each fresh ZIP folder has its own profile by default.

The [startup code](../../Source/Drey/Drey.cpp) uses Unreal's fast pipeline batch during the skippable intro. On exit it covers the viewport and suppresses game input while jobs remain. If the count stalls for 30 seconds it logs a warning and resumes play. Development builds sample video memory every second and log the first sizeable allocation, increases of at least 256 MiB and changes in VRAM pressure.

## Verification on 16 December 2026

- Windows Development, RX 7900 XTX, DX12 SM6. The [cook](../../Saved/PerfPass/Cook.log) accepted 477 recorded pipeline descriptions from nine recordings and packed 305 graphics and 179 compute entries including cook-time additions. The [full film](../../Saved/PerfPass/natural-final.log) and [Space skip](../../Saved/PerfPass/skip-final.log) finished with no pending jobs. An [artificial one-entry batch](../../Saved/PerfPass/skip-loader.log) left 442 pending on skip, then cleared in 11.75 seconds. All three exited 0. The film hash matches the approved 38-second master. One graphics pipeline still logged a miss in Orbital. The [High run](../../Saved/PerfPass/highDefault.log) logged no pipeline creations over the 20 ms hitch threshold. The [control](../../Saved/PerfPass/highUserOnly.log) also had no such hitches, so the local runs cannot quantify a cold-start improvement.
- Fresh [automatic selection](../../Saved/PerfPass/initial.log) chose Epic at 1440p. A [synthetic GPU score of 60](../../Saved/PerfPass/verify.log) chose High including fog and persisted into [Blackpine](../../Saved/PerfPass/verifyMap.log) without another benchmark.
- The [old packaged textures](../../Saved/PerfPass/base.log) and [new packaged textures](../../Saved/PerfPass/forest3.log) show the ten decal atlases changing from 535.625 MiB fixed to 32.25 MiB maximum combined. They now cook at 2048 square, DXT1 or BC5 with 12 mips. Source pixels and UVs are preserved. The [one-time import settings script](../../Tools/Performance/decals.py) is only needed after restoring the original pack.
- [Solo extraction](../../Saved/PerfPass/fullpad2.log) used a temporary local harness, a stationary invulnerable player, a 30 Hz simulation step and offscreen 2560 × 1440 High. It included the Matriarch and final wave. For 5,400 [capture frames](../../Saved/PerfPass/user-fullpad2/Saved/Profiling/CSV/Profile(20261216_220955).csv) local GPU memory peaked at 3,395 MiB. GPU time was 4.96 ms median and 7.65 ms p95. Parallel animation evaluation totalled 0.53 ms p95. The harness was removed before the final build.
- In a separate [pad capture](../../Saved/PerfPass/pad2.log) one view processed 2,013 primitives, frustum culled 1,194 and occluded 706. Active Brood meshes reported all four predicted detail levels. These counts include offscreen active meshes. Keep the current animation policy until profiling justifies a change, since hit checks use bone poses.
- The instrumented runs with Unreal CSV capture returned 777003 after log close, including with the file cache disabled. Normal timed exits succeeded. These tests used a warm AMD driver cache. A cold RTX 3070 run, moving players and four-player extraction remain unverified.

## Retesting and refreshing

Extract the ZIP to a new folder, launch Drey, skip once with Space, then reopen the same folder and watch the film. Check `Drey/Saved/Logs/Drey.log` for `Drey first run`, `Drey pipelines`, `LogPSOHitching` and `Drey VRAM`. On 8 GiB hardware test the full mission at High. Check the decals up close at the mill and station and watch for demoted memory at extraction. Retain the log from the first launch.

Regular cooks consume [the stable Windows cache](../../Build/Windows/PipelineCaches/Drey_PCD3D_SM6.spc). Refresh after substantial rendering changes. Use one Windows Development cook and keep its matching shader keys. Run the packaged game with the following arguments to record the film, lobby, mission and quality tiers, exiting normally after each run.

```text
-NoSteam -logPSO -ini:Engine:[ConsoleVariables]:r.PSOPrecaching=0,[ConsoleVariables]:r.ShaderPipelineCache.OnlyOpenUserCache=1
```

Collect the resulting `Saved/CollectedPSOs/*.rec.upipelinecache` files together. Run [BuildCache.ps1](../../Tools/Performance/BuildCache.ps1) with `-Recordings` pointing to that folder, then cook again. Check the rejected count in the cook log and confirm the packaged game enqueues the expected tasks with no missing shaders. Only the stable description file belongs in source control.
