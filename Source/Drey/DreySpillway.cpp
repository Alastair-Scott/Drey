#include "DreyGameState.h"

#include "Blackpine/BlackpineFacilities.h"
#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"

int32 ADreyGameState::RelayWindow() const
{
    int32 Crew = 0;
    for (const APlayerState* Member : PlayerArray)
    {
        if (Member && !Member->IsOnlyASpectator()) ++Crew;
    }
    return Crew <= 1 ? 20 : Crew == 2 ? 14 : 8;
}

double ADreyGameState::BridgeSecondsLeft() const
{
    return bBridgeOpen ? 0.0 : FMath::Clamp(BridgeStartedAt + BridgeDuration - GetServerWorldTimeSeconds(), 0.0, BridgeDuration);
}

void ADreyGameState::ExpireRelay()
{
    if ((Relays == 1 || Relays == 2) && GetServerWorldTimeSeconds() >= RelayExpiresAt)
    {
        // Keep the old deadline for the brief reset notice and the mill checkpoint.
        Relays = 0;
        ForceNetUpdate();
        UE_LOG(LogTemp, Display, TEXT("Spillway relay timed out at %.2f"), GetServerWorldTimeSeconds());
    }
}

namespace
{
    // Keep thin wire and fall protection out of visibility and floor traces.
    UBoxComponent* PawnBlocker(AActor& Owner, FVector Centre, FVector Extent, FQuat Rotation = FQuat::Identity)
    {
        auto* Wall = NewObject<UBoxComponent>(&Owner, NAME_None, RF_Transient);
        Wall->SetCanEverAffectNavigation(false);
        Wall->SetGenerateOverlapEvents(false);
        Wall->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Wall->SetCollisionObjectType(ECC_WorldDynamic);
        Wall->SetCollisionResponseToAllChannels(ECR_Ignore);
        Wall->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
        Wall->InitBoxExtent(Extent);
        Wall->SetWorldLocationAndRotation(Centre, Rotation);
        Wall->RegisterComponent();
        return Wall;
    }

    // Reuse the baked navmesh. Keep the original collision if a replacement isn't packaged.
    void ReplaceCollision(AActor& Owner, UStaticMeshComponent& Original, const TCHAR* Name)
    {
        UStaticMesh* Mesh = Blackpine::LoadLayer(Name);
        if (!Mesh)
        {
            UE_LOG(LogTemp, Warning, TEXT("Missing Blackpine collider %s"), Name);
            return;
        }
        auto* Proxy = Blackpine::PlaceMesh(Owner, Mesh, FVector::ZeroVector, 0, 1);
        Proxy->SetVisibility(false);
        Proxy->SetCastShadow(false);
        Proxy->SetCollisionProfileName(TEXT("BlockAll"));
        Original.SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
}

void ADreyGameState::CreateSpillway()
{
    int32 Fences = 0, Stones = 0;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("Blackpine.BridgeWest"))) WestLeaf = *It;
        if (It->ActorHasTag(TEXT("Blackpine.BridgeEast"))) EastLeaf = *It;
        auto* Piece = It->GetStaticMeshComponent();
        UStaticMesh* Mesh = Piece->GetStaticMesh();
        if (!Mesh) continue;
        const FName Name = Mesh->GetFName();
        if (Name == TEXT("SM_MillYard"))
            ReplaceCollision(*this, *Piece, TEXT("MillCollider"));
        else if (Name == TEXT("SM_Outcrops"))
            ReplaceCollision(*this, *Piece, TEXT("TalusCollider"));
        else if (Name == TEXT("SM_Rock"))
        {
            // SM_Rock has zero simple shapes. Approximate individual bank stones
            // by their mean radius without pulling fine gravel into the sweep.
            const FVector Radius = Mesh->GetBoundingBox().GetExtent() * Piece->GetComponentScale().GetAbs();
            auto* Stone = NewObject<USphereComponent>(this, NAME_None, RF_Transient);
            Stone->SetMobility(EComponentMobility::Static);
            Stone->SetCanEverAffectNavigation(false);
            Stone->SetGenerateOverlapEvents(false);
            Stone->SetCollisionProfileName(TEXT("BlockAll"));
            Stone->InitSphereRadius(float((Radius.X + Radius.Y + Radius.Z) / 3.));
            Stone->SetWorldLocation(Piece->Bounds.Origin);
            Stone->RegisterComponent();
            ++Stones;
        }
        else if (Name == TEXT("SM_Fence_Sag") || Name == TEXT("SM_Fence_Torn") ||
                 Name == TEXT("SM_Fence_Post") || Name == TEXT("SM_Fence_01"))
        {
            // Keep the panel's lean, including the sections lying flat in the brush.
            const FTransform& Pose = Piece->GetComponentTransform();
            FVector Extent = Mesh->GetBoundingBox().GetExtent() * Pose.GetScale3D().GetAbs();
            if (Name == TEXT("SM_Fence_Sag") || Name == TEXT("SM_Fence_Torn"))
                Extent = FVector(153, 9, 99);
            PawnBlocker(*this, Piece->Bounds.Origin, Extent, Pose.GetRotation());
            ++Fences;
        }
    }
    if (!WestLeaf.IsValid() || !EastLeaf.IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Spillway needs both tagged bridge leaves"));
    }

    UE_LOG(LogTemp, Display, TEXT("Blackpine collision: %d fences, %d bank stones"), Fences, Stones);
    // The closed span blocks both banks. Permanent guards flank the 8.3 m lane
    // after it opens, so jumping the side rails can't strand anyone below.
    const FVector Span(31500, -2800, 600);
    BridgeBarrier = PawnBlocker(*this, Span, {1930, 30000, 15000});
    for (int Side : {-1, 1})
        PawnBlocker(*this, Span + FVector(0, Side * 15415, 0), {1900, 15000, 15000});
    UpdateSpillway();
}

void ADreyGameState::UpdateSpillway()
{
    // Each lever follows its replicated bit, including a reset after a failed link.
    for (int Index = 0; Index < 2; ++Index)
    {
        if (auto* Handle = RelayHandles[Index].Get())
        {
            const double Target = (Relays & (1 << Index)) ? -112. : 0.;
            const double Roll = Handle->GetRelativeRotation().Roll;
            if (!FMath::IsNearlyEqual(Roll, Target))
            {
                const double Angle = FMath::FInterpConstantTo(Roll, Target, GetWorld()->GetDeltaSeconds(), 360.);
                Handle->SetRelativeRotation(FRotator(0, 0, Angle));
            }
        }
    }
    if (!BridgeBarrier || !BridgeBarrier->IsCollisionEnabled()) return;
    if (HasAuthority())
    {
        ExpireRelay();
        if (Relays == 3 && BridgeSecondsLeft() <= 0)
        {
            bBridgeOpen = true;
            ForceNetUpdate();
        }
    }

    // Each machine samples the same motion, including clients joining mid-descent.
    const double Angle = Relays == 3 ? 68.0 * BridgeSecondsLeft() / BridgeDuration : 68.0;
    if (Angle != LastBridgeAngle)
    {
        if (WestLeaf.IsValid()) WestLeaf->SetActorRotation(FRotator(Angle, 0, 0));
        if (EastLeaf.IsValid()) EastLeaf->SetActorRotation(FRotator(-Angle, 0, 0));
        LastBridgeAngle = Angle;
    }
    if (bBridgeOpen)
    {
        BridgeBarrier->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        UE_LOG(LogTemp, Display, TEXT("Spillway open after %.2fs, west %.1f east %.1f"),
            GetServerWorldTimeSeconds() - BridgeStartedAt,
            WestLeaf.IsValid() ? WestLeaf->GetActorRotation().Pitch : -1.,
            EastLeaf.IsValid() ? EastLeaf->GetActorRotation().Pitch : -1.);
    }
}
