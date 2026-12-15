#include "DreyGameState.h"

#include "Audio/DreyAudio.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace
{
    constexpr double Tile = 800;
    const FVector Drift(108, -58, -1040);
}

void ADreyGameState::CreateRain()
{
    Rain = NewObject<UInstancedStaticMeshComponent>(this);
    Rain->SetMobility(EComponentMobility::Movable);
    Rain->SetStaticMesh(Box);
    Rain->SetCanEverAffectNavigation(false);
    Rain->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Rain->SetGenerateOverlapEvents(false);
    Rain->SetCastShadow(false);
    Rain->SetVisibleInRayTracing(false);
    Rain->SetReceivesDecals(false);
    Rain->SetCullDistances(0, 1510);

    // Stream a single lit batch past the camera. Identical neighbouring tiles
    // let the entire field wrap without updating individual drops every frame.
    TArray<FTransform> Drops;
    FRandomStream Random(793);
    const FQuat Rotation = FQuat::FindBetweenNormals(FVector::UpVector, Drift.GetSafeNormal());
    for (int32 I = 0; I < 92; ++I)
    {
        const FVector Offset = FVector(Random.FRand(), Random.FRand(), Random.FRand()) * Tile;
        const float Width = Random.FRandRange(.0018f, .0034f);
        const FVector Scale(Width, Width, Random.FRandRange(.095f, .21f));
        for (int32 X = -2; X < 2; ++X)
        {
            for (int32 Y = -2; Y < 2; ++Y)
            {
                for (int32 Z = -1; Z < 1; ++Z)
                {
                    Drops.Emplace(Rotation, Offset + FVector(X,Y,Z) * Tile, Scale);
                }
            }
        }
    }
    Rain->AddInstances(Drops, false, false, false);
    Rain->RegisterComponent();
    Rain->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(.29, .36, .42));
}

void ADreyGameState::UpdateRain()
{
    auto* PC = GetWorld()->GetFirstPlayerController();
    if (!Rain || !PC || !PC->PlayerCameraManager)
    {
        return;
    }
    const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
    const FVector Position = PC->GetViewTarget() ? PC->GetViewTarget()->GetActorLocation() : Eye;
    const bool Outside = !Finished() && DreyAudio::StationShelter(Position) < .5f;
    if (Rain->IsVisible() != Outside)
    {
        Rain->SetVisibility(Outside);
    }
    if (Outside)
    {
        const FVector Offset = Drift * GetWorld()->GetTimeSeconds();
        Rain->SetWorldLocation(Offset + (Eye - Offset).GridSnap(Tile));
    }
}
