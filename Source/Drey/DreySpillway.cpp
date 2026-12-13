#include "DreyGameState.h"

#include "Components/BoxComponent.h"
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

void ADreyGameState::CreateSpillway()
{
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("Blackpine.BridgeWest"))) WestLeaf = *It;
        if (It->ActorHasTag(TEXT("Blackpine.BridgeEast"))) EastLeaf = *It;
    }
    if (!WestLeaf.IsValid() || !EastLeaf.IsValid())
    {
        UE_LOG(LogTemp, Error, TEXT("Spillway needs both tagged bridge leaves"));
    }

    // The closed span also cuts off the river bed and both banks. Keep the baked
    // deck and navigation intact so the route is usable the instant it locks down.
    BridgeBarrier = NewObject<UBoxComponent>(this);
    BridgeBarrier->SetCanEverAffectNavigation(false);
    BridgeBarrier->SetGenerateOverlapEvents(false);
    BridgeBarrier->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    BridgeBarrier->SetCollisionObjectType(ECC_WorldDynamic);
    BridgeBarrier->SetCollisionResponseToAllChannels(ECR_Ignore);
    BridgeBarrier->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    BridgeBarrier->InitBoxExtent(FVector(1930, 30000, 15000));
    BridgeBarrier->SetWorldLocation(FVector(31500, -2800, 600));
    BridgeBarrier->RegisterComponent();
    UpdateSpillway();
}

void ADreyGameState::UpdateSpillway()
{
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
