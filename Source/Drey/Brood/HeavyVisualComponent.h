#pragma once

#include "CoreMinimal.h"
#include "BroodMotion.h"
#include "Components/ActorComponent.h"
#include "../DreyHeavy.h"
#include "HeavyVisualComponent.generated.h"

class UAnimSequence;
class UPointLightComponent;
class USkeletalMesh;
class USkeletalMeshComponent;

USTRUCT()
struct FDreyHeavyArt
{
    GENERATED_BODY()

    UPROPERTY()
    TObjectPtr<USkeletalMesh> Mesh;

    UPROPERTY()
    TObjectPtr<USkeletalMesh> Fur;

    UPROPERTY()
    float FurLengthCm = 0.f;

    UPROPERTY()
    TObjectPtr<UAnimSequence> Pursuit;

    UPROPERTY()
    TObjectPtr<UAnimSequence> Action;

    UPROPERTY()
    float StrideCm = 0.f;
};

UCLASS()
class DREY_API UHeavyVisualComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UHeavyVisualComponent();
    void UpdatePose(EDreyHeavyKind Kind, bool bActing, float Elapsed);
    void ApplyWound(const FDreyWound& Wound);
    void LeaveBody(const FDreyWound& FinalWound);
    FVector GetHeadLocation() const;
    FVector GetMouthLocation() const;

private:
    FBroodMotion Motion;

    void UpdatePouches(float Elapsed, bool bSpitting);

    UPROPERTY(Transient)
    TArray<TObjectPtr<UPointLightComponent>> PouchLights;

    UPROPERTY()
    TMap<EDreyHeavyKind, FDreyHeavyArt> Art;

    UPROPERTY()
    TObjectPtr<UAnimSequence> QueenIdle;

    UPROPERTY()
    TObjectPtr<UAnimSequence> QueenBrood;

    UPROPERTY()
    TObjectPtr<UAnimSequence> QueenCharge;

    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Skin;
};
