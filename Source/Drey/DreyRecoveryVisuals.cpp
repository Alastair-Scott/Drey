#include "DreyGameState.h"

#include "Blackpine/BlackpineFacilities.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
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
    Blackpine::DressFacilities(*this, RelayHandles);

    auto FillLight = [this](USceneComponent* Pivot, FVector Offset, FLinearColor Hue, float Power, float Reach)
    {
        auto* Light = NewObject<UPointLightComponent>(this);
        if (Pivot)
        {
            Light->SetupAttachment(Pivot);
        }
        else
        {
            Light->SetMaxDrawDistance(7100);
            Light->SetMaxDistanceFadeRange(1700);
        }
        Light->SetRelativeLocation(Offset);
        Light->SetCastShadows(false);
        Light->SetIntensityUnits(ELightUnits::Candelas);
        Light->SetIntensity(Power);
        Light->SetLightColor(Hue);
        Light->SetSourceRadius(14);
        Light->SetAttenuationRadius(Reach);
        Light->SetVolumetricScatteringIntensity(.08f);
        Light->RegisterComponent();
    };
    // Bounce from the mill service lamps, freestanding tractor and lab overheads.
    FillLight(nullptr, {26000,-4970,969}, FLinearColor(1.f,.37f,.09f), 127.f, 678.f);
    FillLight(nullptr, {34626,-3372,936}, FLinearColor(.28f,.55f,.98f), 108.f, 680.f);
    for (int Y : {-16670,-15730})
        FillLight(nullptr, FVector(53600,Y,4010), FLinearColor(.11f,.72f,.86f), 51.f, 686.f);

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

    for (auto Goal : {EDreyGoal::RelayA, EDreyGoal::RelayB})
    {
        Lamps.Add(Part(nullptr, Box, LocationOf(Goal) + FVector(16,0,56), {5,80,8}, Amber, true));
    }
    // The west-facing socket is above the original interaction marker. Reuse
    // its guide light transform when the cylinder replaces the light on docking.
    Lamps.Add(Part(nullptr, Cylinder, LocationOf(EDreyGoal::Beacon) + FVector(48,0,107),
        {22,22,4}, Amber, true, FRotator(90,0,0)));

    CoreVisual = Root();
    if (auto* Core = Blackpine::LoadProp(TEXT("Core")))
    {
        const double Scale = 46 / Core->GetBoundingBox().GetSize().Z;
        Blackpine::PlaceMesh(*this, Core, {0,0,-23}, 180, Scale, CoreVisual);
        FillLight(CoreVisual, {-18,0,4}, FLinearColor(.06f,.62f,1.f), 3.f, 135.f);
        Part(CoreVisual, Cylinder, {0,0,23}, {10,10,1.5}, Ice, true);
    }
    else
    {
        Part(CoreVisual, Cylinder, {0,0,0}, {25,25,42}, Ice, true);
        for (int Side : {-1, 1})
        {
            Part(CoreVisual, Cylinder, FVector(0,0,Side*21), {30,30,8}, Trim);
            Part(CoreVisual, Box, FVector(0,Side*13,0), {8,5,44}, Paint);
        }
    }

    Shuttle = Root();
    if (auto* Lander = Blackpine::LoadProp(TEXT("Shuttle")))
    {
        // Park west of the boarding marker, with the toe of the gangway on the H.
        const FBox Bounds = Lander->GetBoundingBox();
        const double Scale = (FVector(1140,1220,545) / Bounds.GetSize()).GetMin();
        Blackpine::PlaceMesh(*this, Lander, {Bounds.Min.X*Scale-235,0,-12}, 180, Scale, Shuttle);
        // The generated hull steps back below the rear hatch. Bridge that recess
        // with a framed airlock so the ramp hinge is supported throughout travel.
        const FVector Hinge(-225,0,173);
        if (auto* Airlock = Blackpine::LoadLayer(TEXT("Airlock")))
            Blackpine::PlaceMesh(*this, Airlock, Hinge, 0, 1, Shuttle);
        else
            Part(Shuttle, Box, {-310,0,314}, {161,214,316}, Trim);
        Part(Shuttle, Box, {-228,0,309}, {5,174,271}, {.004,.008,.012}, true);
        Part(Shuttle, Box, {-224,0,449}, {6,137,4}, Ice, true);
        ShuttleRamp = NewObject<USceneComponent>(this);
        ShuttleRamp->SetupAttachment(Shuttle);
        ShuttleRamp->SetRelativeLocation(Hinge);
        ShuttleRamp->RegisterComponent();
        if (auto* Gangway = Blackpine::LoadLayer(TEXT("Gangway")))
            Blackpine::PlaceMesh(*this, Gangway, FVector::ZeroVector, 0, 1, ShuttleRamp);
        else
            Part(ShuttleRamp, Box, {154,0,-7}, {308,186,14}, Trim);
        for (int Side : {-1,1})
        {
            Part(Shuttle, Box, FVector(-225,Side*99,307), {8,4,245}, Amber, true);
            Part(ShuttleRamp, Box, FVector(154,Side*80,1), {297,3,2}, Amber, true);
            FillLight(Shuttle, FVector(-202,Side*119,148), FLinearColor(1.f,.31f,.06f), 106.f, 472.f);
        }
        FillLight(Shuttle, {-686,0,25}, FLinearColor(.22f,.55f,1.f), 335.f, 825.f);
    }
    else
    {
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
    const bool bCoreVisible = bBridgeOpen;
    if (CoreVisual->IsVisible() != bCoreVisible)
    {
        CoreVisual->SetVisibility(bCoreVisible, true);
    }
    if (bExtracted)
    {
        // Transfer the cylinder to the airlock before the ramp closes and the hull lifts.
        if (CoreVisual->GetAttachParent() != Shuttle)
        {
            CoreVisual->AttachToComponent(Shuttle, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
            CoreVisual->SetRelativeLocation(ShuttleRamp ? FVector(-203, 55, 204) : FVector(0, 0, 317));
        }
    }
    else if (bCoreVisible)
    {
        auto* Body = IsValid(Carrier) ? Carrier->GetMesh() : nullptr;
        auto* Suit = Body ? Body->GetSkeletalMeshAsset() : nullptr;
        if (Suit)
        {
            // A replicated suit can replace the initial mesh on the same component.
            if (CoreVisual->GetAttachParent() != Body || MountedSuit.Get() != Suit)
            {
                static const FName Spine(TEXT("spine_04"));
                const int32 Bone = Body->GetBoneIndex(Spine);
                if (Bone != INDEX_NONE && CoreVisual->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, Spine))
                {
                    // Measured canister centres in the reference pose. Manny faces +Y.
                    const FName Name = Suit->GetFName();
                    const double Depth = Name == TEXT("SK_Finch") ? 23. : Name == TEXT("SK_Rook") ? 36. :
                        Name == TEXT("SK_Pip") ? 33. : 29.;
                    const FTransform Mount(FRotator(0, 90, 0), FVector(0, -Depth, 129));
                    const auto Ref = Suit->GetRefSkeleton().GetBoneAbsoluteTransform(Bone);
                    CoreVisual->SetRelativeTransform(Mount.GetRelativeTransform(Ref));
                    MountedSuit = Suit;
                }
            }
        }
        else
        {
            if (CoreVisual->GetAttachParent())
                CoreVisual->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
            if (DockedAt > 0 && DroppedCore.IsZero())
                CoreVisual->SetWorldLocationAndRotation(Lamps[2]->GetComponentLocation(), Lamps[2]->GetComponentRotation());
            else
                CoreVisual->SetWorldLocationAndRotation(LocationOf(EDreyGoal::Archive), FRotator::ZeroRotator);
        }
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
        const double SinceBoarding = bExtracted ? GetServerWorldTimeSeconds() - LiftOff : 0;
        if (ShuttleRamp)
        {
            const double Closed = FMath::SmoothStep(0., 1.12, bExtracted ? SinceBoarding : Left);
            ShuttleRamp->SetRelativeRotation(FRotator(FMath::Lerp(-36.5, 87., Closed), 0, 0));
        }
        const double Lift = FMath::Square(SinceBoarding);
        Shuttle->SetWorldLocation(LocationOf(EDreyGoal::Shuttle) + FVector(4200 * Approach, 0, 3600 * Approach + 70 * Lift));
    }
}
