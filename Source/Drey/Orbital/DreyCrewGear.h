#pragma once

#include "../DreyLoadout.h"

class UMaterialInterface;
class UStaticMesh;

namespace DreyCrewGear
{
    // Mesh-local centimetres. The hand prop and back harness each render as one mesh.
    struct FModel
    {
        UStaticMesh* Held;
        UStaticMesh* Harness;
        FVector Tip;
    };

    FModel Build(UObject* Outer, EDreyLoadout Kit, FLinearColor Stripe,
        UMaterialInterface* Surface, UMaterialInterface* Emission);
}
