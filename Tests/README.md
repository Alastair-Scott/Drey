# Drey checks

Build [DreyEditor](../Docs/Integration/README.md#build-and-play) first. Run one test at a time from the project root with Python 3.10 or later. Set UE_ENGINE to the engine's Engine directory for a non-default install. The [Blackpine tests](Campaign/blackpine.py) use editor games, scripted placement, accelerated time and loopback networking. Logs go to a new folder in `Saved/Tests`.

~~~powershell
python Tests/Campaign/blackpine.py solo
python Tests/Campaign/blackpine.py duo
~~~

- **Solo** checks the ridge turn, discovery order, relay expiry and reverse link, bridge opening, core handoff, timed defence and extraction while the Matriarch is still active.
- **Duo** checks that the guest can discover the bridge, the host can reveal the controls, both receive the state and the pair gets 14 seconds to link the switches.
- **Packaging** runs from the [Windows build](../Docs/Development/Packaging.md). To repeat it independently, run `python Tests/Packaging/verify.py Builds/Latest/Drey-Windows.zip`.

## In a real squad

- On both trails, check that the first mutation leaves **Reach Station 09** visible. Turn away from a discovery and confirm it persists. Retry the relay and check the three or four player window is eight seconds.
- Down a carrier. Retrieve the core with another pilot, cancel a revive, then finish a three-second revive. A full wipe before docking should return the squad to a checkpoint.
- Repel the [Matriarch](../Docs/Systems/Matriarch.md) with concentrated damage. Check the hidden threshold, shared bonus, absence of kill credit and continued defence. Repeat with her still active.
- At touchdown try boarding empty-handed, retrieve the core, then board as carrier. Check the flight log and return to Orbital.
- Test invites and rejoining on separate Steam accounts. Use the [performance procedure](../Docs/Development/Performance.md) for frame time and graphics work.

Keep normal playtests separate from the scripted timing checks. The scripts do not measure combat balance or remote Steam connectivity.
