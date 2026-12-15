#pragma once

#include "CoreMinimal.h"
#include "DreyLoadout.generated.h"

// Slot determines identity and highlight colour. Loadouts can be shared.
UENUM()
enum class EDreyLoadout : uint8 { Lead, Scout, Heavy, Medic };

namespace DreyKit
{
    struct FMagazine
    {
        int32 Capacity;
        float ReloadSeconds;
        int32 Damage;
    };

    inline constexpr FMagazine Magazine(EDreyLoadout Kit)
    {
        switch (Kit)
        {
        case EDreyLoadout::Scout: return {8, .5f, 180}; // One shell per cycle.
        case EDreyLoadout::Heavy: return {90, 4.2f, 18};
        case EDreyLoadout::Medic: return {24, 1.3f, 18};
        default: return {30, 1.8f, 22};
        }
    }

    inline const TCHAR* Role(EDreyLoadout Kit)
    {
        switch (Kit)
        {
        case EDreyLoadout::Lead:  return TEXT("LEAD");
        case EDreyLoadout::Scout: return TEXT("SCOUT");
        case EDreyLoadout::Heavy: return TEXT("HEAVY");
        case EDreyLoadout::Medic: return TEXT("MEDIC");
        }
        return TEXT("");
    }

    inline const TCHAR* Weapon(EDreyLoadout Kit)
    {
        switch (Kit)
        {
        case EDreyLoadout::Lead:  return TEXT("BURST RIFLE");
        case EDreyLoadout::Scout: return TEXT("SHOTGUN");
        case EDreyLoadout::Heavy: return TEXT("HEAVY MG");
        case EDreyLoadout::Medic: return TEXT("PULSE CARBINE");
        }
        return TEXT("");
    }
}
