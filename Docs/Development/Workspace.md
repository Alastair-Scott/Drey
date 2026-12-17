# Working on Drey

Start with the [Windows setup](../Integration/README.md#build-and-play). A clone with Git LFS contains the runtime maps, finished movie, cooked-input assets and the stable Windows pipeline description. Packaging does not require Blender, asset generation, local test logs or third-party service credentials.

## Where things belong

| Area | Location |
| --- | --- |
| Story and world design | [Campaign draft](../Design/LoreAndCampaign.md) and [PDF](../Design/Drey-Lore-and-Campaign.pdf) |
| Playable drops | [Blackpine Valley](../Campaigns/Blackpine/README.md) and [map production](../Blackpine/README.md) |
| Shared systems | [Loadouts](../Systems/Loadouts.md), [movement](../Systems/Movement.md), [creatures](../Systems/CreatureSizes.md), [settings](../Systems/Settings.md) |
| Original assets | [Creature rigs](../../Assets/Creatures/), [Frontier](../../Assets/Frontier/), [audio](../Audio/Sources.md) and [third-party sources](../../Assets/ThirdParty/) |
| Art direction | [Board](../../mockups/Blackpine-v1/Studio.html), [concepts](../../Assets/ConceptReferences/) and [crew references](../../Assets/Frontier/References/) |
| Historical work | [Development notes](../Archive/), [model comparisons](../../Assets/Archive/Ash/README.md) and the [local archive](../../Archive/README.md) |
| Build and verification | [Tests](../../Tests/README.md), [packaging](Packaging.md) and [performance](Performance.md) |

Keep reusable scripts in Tools and run them from the repository root. Use a fresh directory in Saved for each experimental run. Save lasting evidence or unique inputs before clearing temporary files. Install optional [rig dependencies](../Assets/README.md) and [audio dependencies](../Audio/README.md) only for those workflows. Rebuild the design PDF with `python Tools/Design/campaign_pdf.py` on Windows with Pillow and ReportLab installed.

## Playtest 8 cleanup, 17 December 2026

The Unreal registry contained 935 packages with no unresolved hard or soft project dependencies. Playtests 7 and 8 both cooked the same 926 project packages. Keep the eight Niagara editor packages and the older Wilds stream mesh referenced by the earlier map work. The current cook uses the Weather mesh. No live Unreal packages were moved or deleted.

The selected Ash model matched the archived evaluation byte for byte. Its comparison now links to the Frontier original. Keep both the project-baseline and playtest-2026-12-15-3 tags for [coat restoration](../Assets/Coats.md). The switcher restored all four current packages byte for byte after a round trip on isolated copies.

The Win64 editor and game built and the ZIP passed both offline map launches with the High preset retained. Scripted solo extraction and two-player discovery checks passed. Remote Steam play, a full squad run and gameplay balance remain manual checks.
