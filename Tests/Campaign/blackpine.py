"""Run Blackpine in UE with real interaction input. No modified game binaries or Steam."""
from pathlib import Path
from contextlib import ExitStack
import argparse
import os
import subprocess
import time
from datetime import datetime

ROOT = Path(__file__).resolve().parents[2]
EDITOR = Path(os.environ.get("UE_ENGINE", "C:/Program Files/Epic Games/UE_5.9/Engine")) / "Binaries/Win64/UnrealEditor-Cmd.exe"
WORLD = "/Game/Blackpine/Maps/L_Blackpine"
PORT = 18144


def place(x, y, z, yaw=0, pitch=0, pilot=0):
    return f"Drey.PlaceCrew {pilot} {x} {y} {z} {pitch} {yaw}"


def interact(events, *frames):
    for frame in frames:
        events[frame] = "Input.+key E 1"
        events[frame + 2] = "Input.-key E"


def launch(stack, out, name, world, events):
    commands = ",".join(f"{i}:{cmd}" for i, cmd in sorted(events.items()))
    args = [EDITOR, ROOT / "Drey.uproject", world, "-game", "-unattended", "-NoSteam",
            "-NoSplash", "-NoLiveCoding", "-NoCrashDialog", "-NoStartupMovies", "-nosound",
            "-multihome=127.0.0.1", f"-port={PORT}", "-nullrhi", "-ForceLogFlush",
            "-csvCaptureFrames=3000", "-csvExecCmds=" + commands, "-corelimit=7",
            f"-ModelContextProtocolPort={8384 if name == 'peer' else 8383}",
            f"-abslog={out / (name + '.log')}", f"-userdir={out / name}"]
    args += ["-UseFixedTimeStep", "-FPS=30"] if name == "solo" else ["-ExecCmds=t.MaxFPS 20"]
    process = subprocess.Popen(args, cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    stack.callback(stop, process)
    return process


def stop(process):
    if process.poll() is None:
        process.kill()
        process.wait()


def check(process, path, *steps):
    if process.wait(timeout=180):
        raise RuntimeError(f"Game failed. See {path}")
    remaining = path.read_text(errors="replace")
    for step in steps:
        _, found, remaining = remaining.partition(step)
        if not found:
            raise RuntimeError(f"Missing or out of order: {step} in {path}")


def solo(stack, out):
    relay_a = place(24700, -5100, 710)
    relay_b = place(28900, -2400, 710)
    mast = place(62950, 6500, 819)
    events = {
        10: "EnableCheats", 15: "God", 40: place(3900, -6500, 910, -24, 5),
        137: place(28000, -2800, 710, 180), 155: place(28000, -2800, 710, 0, 14),
        # Let A expire, then link in reverse order.
        192: relay_a, 228: "slomo 5", 352: "slomo 1", 367: relay_b, 391: relay_a,
        410: place(28000, -2800, 710, 0, 14), 430: "slomo 5", 810: "slomo 1",
        825: place(52100, -16200, 3717), 865: place(53200, -16400, 3717),
        887: place(53700, -16400, 3717), 945: place(62000, 2500, 810, 90),
        # Leave the Matriarch active. Wait for touchdown, retrieve the core, then board.
        966: mast, 1005: "slomo 6", 1925: "slomo 1", 1930: mast,
        1980: place(62000, 6500, 822, 90), 2002: "quit",
    }
    interact(events, 211, 377, 402, 906, 984, 1954, 1994)
    for frame in range(182, 1940, 31):
        events.setdefault(frame, "DestroyAll DreyNibbler")
    game = launch(stack, out, "solo", WORLD, events)
    check(game, out / "solo.log", "Ridge turn for", "EDreyDiscovery::Bridge",
          "EDreyDiscovery::Controls", "window 20s", "Spillway relay timed out",
          "Spillway relay 2 armed", "Spillway open", "EDreyDiscovery::Station",
          "EDreyDiscovery::Core", "carrier=DreyCharacter_0 dock=0.00", "EDreyDiscovery::Pad",
          "carrier=None dock=", "Drey Matriarch bonus active", "carrier=DreyCharacter_0 dock=",
          "Drey mission extracted after")


def duo(stack, out):
    # Only the guest sees the raised bridge. Only the host approaches the switch.
    events = {10: "EnableCheats", 15: "God", 320: place(28000, -2800, 710, 0, 13, 1),
              377: place(24700, -5100, 710), 515: "quit"}
    interact(events, 418)
    host = launch(stack, out, "host", WORLD + "?listen", events)
    log = out / "host.log"
    deadline = time.monotonic() + 90
    while not (log.exists() and f"listening on port {PORT}" in log.read_text(errors="replace")):
        if host.poll() is not None or time.monotonic() > deadline:
            raise RuntimeError(f"Host did not start. See {log}")
        time.sleep(.25)
    polls = {i: "getall DreyGameState Discovery" for i in range(40, 490, 15)}
    peer = launch(stack, out, "peer", f"127.0.0.1:{PORT}", {**polls, 498: "quit"})
    check(host, log, "Join succeeded", "EDreyDiscovery::Bridge", "EDreyDiscovery::Controls", "window 14s")
    check(peer, out / "peer.log", "Discovery = Bridge", "Discovery = Controls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["solo", "duo"])
    mode = parser.parse_args().mode
    out = ROOT / "Saved/Tests" / (mode + datetime.now().strftime("-%Y%m%d-%H%M%S"))
    out.mkdir(parents=True)
    with ExitStack() as stack:
        (solo if mode == "solo" else duo)(stack, out)
    print("Passed", out)
