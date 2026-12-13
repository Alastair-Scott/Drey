#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "../DreyHeavy.h"
#include "HeavyVisualComponent.generated.h"

class UAnimSequence;
class USkeletalMesh;
class USkeletalMeshComponent;

USTRUCT()
struct FDreyHeavyArt
{
    GENERATED_BODY()

    UPROPERTY()
    TObjectPtr<USkeletalMesh> Mesh;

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
    FVector GetHeadLocation() const;
    FVector GetMouthLocation() const;

private:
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
