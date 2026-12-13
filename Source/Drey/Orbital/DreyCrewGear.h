#pragma once

#include "../DreyLoadout.h"

class UMaterialInterface;
class UStaticMesh;

namespace DreyCrewGear
{
    UStaticMesh* BuildHarness(UObject* Outer, EDreyLoadout Kit, FLinearColor Stripe,
        UMaterialInterface* Surface, UMaterialInterface* Emission);
}
