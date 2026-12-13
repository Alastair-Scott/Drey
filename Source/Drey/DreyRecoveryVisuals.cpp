#include "DreyGameState.h"

#include "Components/LightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "DreyCharacter.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"

// Cosmetic only. Derive the approach, landing and carried core from the replicated mission clock.
void ADreyGameState::CreateRecoveryVisuals()
{
    auto Root = [this]()
    {
        auto* Pivot = NewObject<USceneComponent>(this);
        Pivot->RegisterComponent();
        return Pivot;
    };
    const FVector Hull(0.14, 0.17, 0.19), Trim(0.032, 0.04, 0.042), Paint(0.86, 0.29, 0.04);
    const FVector Ice(0.25, 5, 9), Amber(14, 4, 0.12);
    auto Part = [this](USceneComponent* Pivot, UStaticMesh* Mesh, FVector Offset, FVector Size,
        FVector Tint, bool bLit = false, FRotator Rotation = FRotator::ZeroRotator)
    {
        auto* Piece = NewObject<UStaticMeshComponent>(this);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetCanEverAffectNavigation(false);
        Piece->SetStaticMesh(Mesh);
        if (Pivot)
        {
            Piece->SetupAttachment(Pivot);
        }
        if (bLit)
        {
            Piece->SetMaterial(0, Emissive);
            Piece->SetCastShadow(false);
        }
        Piece->SetRelativeLocationAndRotation(Offset, Rotation);
        Piece->SetRelativeScale3D(Size / 100);
        Piece->RegisterComponent();
        Piece->SetVectorParameterValueOnMaterials(TEXT("Color"), Tint);
        return Piece;
    };

    for (auto Goal : {EDreyGoal::RelayA, EDreyGoal::RelayB, EDreyGoal::Beacon})
    {
        Lamps.Add(Part(nullptr, Cylinder, LocationOf(Goal) + FVector(0,0,60), {14,14,32}, Amber, true));
    }
    CoreVisual = Root();
    Part(CoreVisual, Cylinder, {0,0,0}, {25,25,42}, Ice, true);
    for (int Side : {-1, 1})
    {
        Part(CoreVisual, Cylinder, FVector(0,0,Side*21), {30,30,8}, Trim);
        Part(CoreVisual, Box, FVector(0,Side*13,0), {8,5,44}, Paint);
    }

    // Open below the cabin so the centre of the touchdown marker remains accessible.
    Shuttle = Root();
    Part(Shuttle, Box, {0,0,396}, {650,370,193}, Hull);
    Part(Shuttle, Box, {0,0,296}, {590,335,22}, Trim);
    Part(Shuttle, Box, {345,0,378}, {164,310,144}, Trim, false, FRotator(-23,0,0));
    Part(Shuttle, Box, {360,0,425}, {150,282,18}, Ice, true, FRotator(-23,0,0));
    Part(Shuttle, Box, {0,0,281}, {280,162,8}, Ice, true);
    for (int Side : {-1, 1})
    {
        Part(Shuttle, Box, FVector(0, Side*190, 403), {570,16,58}, Paint);
        Part(Shuttle, Box, FVector(-110,Side*263,390), {280,250,62}, Hull, false, FRotator(0,-Side*18,0));
        for (int End : {-1, 1})
        {
            const FVector Pad(End*208, Side*242, 0);
            Part(Shuttle, Cylinder, Pad + FVector(0,0,154), {30,30,288}, Trim);
            Part(Shuttle, Box, Pad + FVector(0,0,12), {129,66,24}, Hull);
            Part(Shuttle, Cylinder, Pad + FVector(0,0,361), {160,160,205}, Trim);
            Part(Shuttle, Cylinder, Pad + FVector(0,0,388), {170,170,82}, Hull);
            Part(Shuttle, Cylinder, Pad + FVector(0,0,321), {166,166,23}, Paint);
            Part(Shuttle, Cylinder, Pad + FVector(0,0,253), {128,128,16}, Ice, true);
            Part(Shuttle, Box, Pad + FVector(0,0,468), {36,24,16}, Amber, true);
        }
    }
    Shuttle->SetVisibility(false, true);
    CoreVisual->SetVisibility(false, true);
}

void ADreyGameState::FindTrailLights()
{
    TArray<UStaticMeshComponent*> Bulbs;
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        if (It->ActorHasTag(TEXT("Blackpine.FaultyEmitter"))) Bulbs.Add(It->GetStaticMeshComponent());
    }
    for (TActorIterator<APointLight> It(GetWorld()); It; ++It)
    {
        if (!It->ActorHasTag(TEXT("Blackpine.FaultyLamp"))) continue;
        const FVector Position = It->GetActorLocation();
        UStaticMeshComponent* Closest = nullptr;
        double RangeSq = 150.0 * 150.0;
        for (auto* Bulb : Bulbs)
        {
            const double DistSq = FVector::DistSquared(Position, Bulb->GetComponentLocation());
            if (DistSq < RangeSq)
            {
                Closest = Bulb;
                RangeSq = DistSq;
            }
        }
        // Slot zero is the cage. Only the glass needs a dynamic material.
        auto* Glass = Closest ? Closest->CreateDynamicMaterialInstance(1) : nullptr;
        if (!Glass)
        {
            UE_LOG(LogTemp, Warning, TEXT("No bulb for faulty trail light at %s"), *Position.ToString());
            continue;
        }
        Bulbs.RemoveSingleSwap(Closest);
        ULightComponent* Light = It->GetLightComponent();
        FRandomStream Pattern(GetTypeHash(FIntVector(Position)));
        const float Offset = Pattern.FRandRange(0.f, 37.f);
        TrailLights.Add(FTrailLight{Light, Glass, Light->Intensity, Offset});
        UE_LOG(LogTemp, Verbose, TEXT("Trail lamp %s at %s offset=%.3f"), *It->GetName(), *Position.ToString(), Offset);
    }
}

void ADreyGameState::UpdateTrailLights()
{
    // Occasional voltage drops, never brighter than the placed light. Sample the
    // same clock on every client without replicating light or material updates.
    const double Now = GetServerWorldTimeSeconds();
    for (const FTrailLight& Lamp : TrailLights)
    {
        ULightComponent* Light = Lamp.Light.Get();
        UMaterialInstanceDynamic* Bulb = Lamp.Glass.Get();
        if (!Light || !Bulb) continue;
        const float Phase = FMath::Fmod(Now + Lamp.Offset, 37.0);
        const float Age = Phase - (Phase >= 30 ? 30 : Phase >= 17 ? 17 : Phase >= 8 ? 8 : 0);
        const float Power = 1.f - .82f * FMath::SmoothStep(0.f, .08f, Age) * (1.f - FMath::SmoothStep(.18f, .56f, Age));
        const float Level = Lamp.Intensity * Power;
        if (Light->Intensity != Level)
        {
            Light->SetIntensity(Level);
            Bulb->SetScalarParameterValue(TEXT("Power"), Power);
        }
    }
}

void ADreyGameState::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    UpdateSpillway();
    UpdateTrailLights();
    UpdateRain();
    if (!Shuttle)
    {
        return;
    }
    Lamps[0]->SetVisibility(!(Relays & 1));
    Lamps[1]->SetVisibility(!(Relays & 2));
    Lamps[2]->SetVisibility(bCoreTaken && DockedAt == 0);
    const bool bCoreVisible = bBridgeOpen && DockedAt == 0;
    if (CoreVisual->IsVisible() != bCoreVisible)
    {
        CoreVisual->SetVisibility(bCoreVisible, true);
    }
    if (bCoreVisible)
    {
        const FVector Position = IsValid(Carrier) ? Carrier->GetActorTransform().TransformPosition(FVector(-31,0,29))
            : LocationOf(EDreyGoal::Archive);
        CoreVisual->SetWorldLocation(Position);
    }
    const double Left = SecondsLeft();
    const bool bArriving = DockedAt > 0 && Left < 8 && !bFailed;
    if (Shuttle->IsVisible() != bArriving)
    {
        Shuttle->SetVisibility(bArriving, true);
    }
    if (bArriving)
    {
        const double Approach = FMath::Square(Left / 8);
        if (bExtracted && !LiftOff)
        {
            LiftOff = GetServerWorldTimeSeconds();
        }
        const double Lift = bExtracted ? FMath::Square(GetServerWorldTimeSeconds() - LiftOff) : 0;
        Shuttle->SetWorldLocation(LocationOf(EDreyGoal::Shuttle) + FVector(4200 * Approach, 0, 3600 * Approach + 70 * Lift));
    }
}
