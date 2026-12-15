#pragma once

#include "CoreMinimal.h"

class AActor;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;

namespace Blackpine
{
    UStaticMesh* LoadProp(const TCHAR* Name);
    UStaticMesh* LoadLayer(const TCHAR* Name);
    UStaticMeshComponent* PlaceMesh(AActor& Owner, UStaticMesh* Mesh, const FVector& Base,
        double Yaw, double Scale, USceneComponent* Parent = nullptr);
    void DressFacilities(AActor& Owner, TWeakObjectPtr<UStaticMeshComponent> (&RelayHandles)[2]);
}
