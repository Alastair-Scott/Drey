"""Verify the distributable itself, including cold launch and settings on the second map."""
import configparser
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[2]
WORK = PROJECT / "Saved/Packaging"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def extract(package, destination):
    require(package.stat().st_size < 2**31, "ZIP exceeds the GitHub release asset limit")
    with ZipFile(package) as archive:
        names = archive.namelist()
        require(len(names) == len(set(n.lower() for n in names)), "Duplicate ZIP entries")
        for name in names:
            n = name.lower()
            require(n.startswith("drey/") and not any(part in n for part in
                    ("..", "\\", ":", "/saved/", "/source/", "steam_appid.txt")) and
                    not n.endswith((".pdb", ".cpp", ".uasset", ".wav", ".py", ".ps1", ".log")) and
                    (not n.endswith(".ini") or n.endswith("/stagedbuild_drey.ini")), name)
        for filename in ["Drey.exe", "Drey Offline.cmd", "Drey/Binaries/Win64/Drey.exe",
                         "Drey/Content/Paks/Drey-Windows.ucas", "Drey/Content/Paks/Drey-Windows.utoc",
                         "Drey/Content/Paks/Drey-Windows.pak"]:
            require("Drey/" + filename in names, "Missing " + filename)
        require(any(n.endswith("/steam_api64.dll") for n in names), "Missing Steam API")
        for packed, source in [("Playtest.txt", "Tools/Steam/Playtest.txt"),
                               ("Audio-Credits.txt", "Docs/Audio/Credits.txt"),
                               ("Drey/Content/Movies/DreyIntro.mp4", "Content/Movies/DreyIntro.mp4")]:
            require(archive.read("Drey/" + packed) == (PROJECT / source).read_bytes(), "Stale " + packed)
        version = int(re.search(rb"Windows playtest (\d+)", archive.read("Drey/Playtest.txt"))[1])
        build = f"blackpine-480-{version:02d}".encode("utf-16le")
        require(build in archive.read("Drey/Drey/Binaries/Win64/Drey.exe"), "Steam build mismatch")
        archive.extractall(destination)  # Checks every entry's CRC before launch.


def launch(root, world):
    log = WORK / (world + ".log")
    args = [root / "Drey/Binaries/Win64/Drey.exe"]
    if world == "Orbital":
        args.append("-ini:Engine:[ConsoleVariables]:sg.Test.GPUPerfIndexOverride=60")
    else:
        args.append("/Game/Blackpine/Maps/L_Blackpine")
    args += ["-NoSteam", "-NoSplash", "-unattended", "-NoCrashDialog", "-nosound",
             "-abslog=" + str(log), "-NoLoadingScreen", "-RenderOffscreen", "-windowed",
             "-ResX=2560", "-ResY=1440", "-ForceRes", "-seconds=3", "-ExecCmds=t.MaxFPS 30"]
    subprocess.run(args, cwd=root, creationflags=subprocess.CREATE_NO_WINDOW, timeout=150, check=True)
    lines = log.read_text(errors="replace")
    require("LogExit: Exiting." in lines and f"Bringing World /Game/{world}/Maps/L_{world}" in lines,
            f"{world} did not load and exit normally. See {log}")
    require(("Drey first run" in lines) == (world == "Orbital"), f"Unexpected benchmark in {world}")
    ini = configparser.ConfigParser(strict=False)
    ini.read(root / "Drey/Saved/Config/Windows/GameUserSettings.ini")
    sg = ini["ScalabilityGroups"]
    require(sg.getint("sg.ResolutionQuality") == 87 and sg.getint("sg.ShadowQuality") == 1
            and ini.getint("Drey.Settings", "Fog") == 2 and len(sg) == 12
            and all(int(v) == 2 for k, v in sg.items() if k not in ("sg.resolutionquality", "sg.shadowquality")),
            f"High preset check failed in {world}")
    print(world, "passed", flush=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as folder:
        extract(Path(sys.argv[1]), folder)
        for map_name in ("Orbital", "Blackpine"):
            launch(Path(folder) / "Drey", map_name)
