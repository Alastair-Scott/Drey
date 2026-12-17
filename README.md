# Drey

Four-player co-op on Windows with Unreal Engine 5.9. Host a crew in Orbital and take it into Blackpine.

## Play

Follow the [Steam playtest guide](Docs/Orbital/Steam.md) for packaged builds. Start the game on every PC, then press **F**, **H** and **I** on the host to invite friends. For LAN play, start everyone with `-NoSteam` and use [direct IP](Docs/Integration/README.md).

Choose a [loadout](Docs/Systems/Loadouts.md) with **L**. The host selects Blackpine with **Enter**, everyone readies with **R**, then the host launches with **Enter**. In Blackpine, **R** reloads from unlimited reserves. Fire to interrupt the Scout's shell-by-shell reload. Press **Esc** to resume, return to the lobby, exit or open [settings](Docs/Systems/Settings.md).

## Project guide

- [Blackpine Valley](Docs/Campaigns/Blackpine/README.md) covers the playable opening mission.
- [Lore and campaign design](Docs/Design/LoreAndCampaign.md) and the [illustrated PDF](Docs/Design/Drey-Lore-and-Campaign.pdf) contain story spoilers and future plans.
- [Workspace guide](Docs/Development/Workspace.md), [tests](Tests/README.md) and [Windows packaging](Docs/Development/Packaging.md) cover the development workflow. The latest verified ZIP is in `Builds/Latest`. Historical downloads are on [GitHub Releases](https://github.com/Alastair-Scott/Drey/releases).

## Develop

Install Git LFS before cloning the [repository](https://github.com/Alastair-Scott/Drey), then run `git lfs pull`. Follow the [Windows build instructions](Docs/Integration/README.md#build-and-play). Both the editor and game start on Orbital. The two playable maps are [Orbital](Docs/Orbital/README.md) and [Blackpine](Docs/Blackpine/README.md).

- [Frontier assets](Docs/Assets/Frontier.md) cover the four crew suits, [boarding](Docs/Assets/Boarding.md), [Blackpine facilities](Docs/Blackpine/Frontier.md) and [creature movement and fur](Docs/Assets/BroodMotion.md).
- [Creature sources and rigs](Docs/Assets/README.md) cover the six original [GLBs](Assets/Creatures/GLBs/), their [editable derivatives](Assets/Creatures/Rigged/) and the [Matriarch](Docs/Assets/Matriarch.md). Unreal uses [Content/Brood](Content/Brood/).
- [Environment and crew assets](Docs/Assets/Packs.md), [audio](Docs/Audio/README.md) and [integration notes](Docs/Integration/README.md) include setup and verification.
- The [local archive](Archive/README.md) holds machine-specific test evidence. Keep the `project-baseline` and `playtest-2026-12-15-3` Git tags for [restoring original coat materials](Docs/Assets/Coats.md).

The repository is currently public. Third-party assets retain their own licences. Use only a packaged Windows build for playtests under the [asset terms](Docs/Assets/Packs.md#acquisition-and-rebuild) and [music terms](Docs/Audio/Sources.md).
