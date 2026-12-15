# Pod boarding

`/Game/Frontier/A_Board` is a 2.5-second, 60 fps sequence on the existing `SK_Mannequin` skeleton. All crew use the same clip. It starts at the first frame of `MM_Idle`, steps onto the sill with the right boot, pivots in three short steps and settles into the chair. Two-bone leg IK, ankle roll, gaze, spine and arm motion are baked offline. Runtime playback only needs the sequence and the stage transform.

## Stage alignment

`FPod::BoardPilot` in `Source/Drey/Orbital/OrbitalStage.cpp` owns the movement. The crew face skeletal +Y. In pod space +X points out towards the camera. The stage turns the pilot towards the entrance over 0.45 seconds before the clip starts. The sequence root stays stationary. Apply each movement below using smoothstep over the given interval, relative to the clip start.

| Seconds | Motion in pod space |
| --- | --- |
| 0.20 to 1.15 | Move X from 124 to 48 cm. The raised floor starts at X 86 cm. |
| 0.57 to 1.02 | Raise Z from -24 cm to the pod floor at 0. |
| 1.15 to 1.80 | Add 180 degrees of yaw. |
| 1.80 to 2.45 | Move X from 48 to 5 cm. The pelvis settles 55 cm above the floor on a 44 cm cushion. |
| 2.45 to 2.50 | Hold the seated pose. Clamp playback here while the hatch closes. |

Keep the curves in the stage and `Tools/Frontier/Board/bake.py` together when changing the pod. The bake removes these movements from each footprint to keep planted boots steady during playback.

## Rebuild and check

From the project root, use Unreal 5.9's PythonScript commandlet for the first and last steps. Run it with `-unattended -nop4 -AllowCommandletRendering -RenderOffscreen -NoSteam`. Keep the intermediate FBX and JSON files under `Saved/Frontier/Board` out of source control.

1. Run `Tools/Frontier/Board/export_idle.py` to export the original idle with its preview mesh.
2. Run `blender -b --factory-startup --python-exit-code 1 -P Tools/Frontier/Board/bake.py` with Blender 5.2. The bake resets the collapsed spare forearm helper only in the generated animation, avoiding a singular FBX transform.
3. Run `Tools/Frontier/Board/import_board.py`. It imports just the sequence, checks the existing skeleton and duration, samples the root and eight joints at every frame, compares the opening pose with the original idle and saves the package. Look for `BOARD_OK` and `validation.json`.

The verified import measured zero root movement, at most 0.060 cm joint deviation across 151 poses and under 0.001 cm deviation from the opening idle. A Blender review covered six poses on all four suits. With the sill at X 86 cm, the deepest measured boot overlap with the raised floor was 0.8 cm, including planted soles.

For a full scene check, launch from Orbital with occupied seats and watch the initial turn, both boot contacts, the pivot and the hatch closing after the crew sit down. The first camera-facing turn is a stage rotation outside the authored clip. In-game captures show the seated crew inside the shells before the doors shut. The plate and straps can overlap the cushions, especially on Rook.
