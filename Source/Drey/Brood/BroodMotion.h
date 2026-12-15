#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "BroodMotion.generated.h"

class ACharacter;
class USkeletalMesh;
class USkeletalMeshComponent;

// Only the most recent shot needs to travel with health. Each peer keeps a short history.
USTRUCT()
struct FDreyWound
{
    GENERATED_BODY()

    UPROPERTY()
    float Remaining = 1.f;

    UPROPERTY()
    FVector_NetQuantize Offset = FVector::ZeroVector;

    UPROPERTY()
    FVector_NetQuantizeNormal Ray = FVector::ZeroVector;

    void Record(const ACharacter& Body, FVector Impact, FVector Direction, float HealthFraction);
};

// Cosmetic state only. Attacks, reveals and vaults keep their replicated clocks.
struct FBroodMotion
{
    FTransform GroundPose(const ACharacter& Body, float Scale, bool bConform, float LiftCm = 0.f);
    float Advance(const ACharacter& Body, float StrideCm);
    void ApplyWound(USkeletalMeshComponent* Skin, const FDreyWound& Wound);
    void UpdateFur(USkeletalMeshComponent& Skin, USkeletalMesh* Hair, float LengthCm, float Amount = 1.f);

private:
    float LastHealth = 1.f;
    int32 NextMark = 0;
    FVector FloorNormal = FVector::UpVector;
    float Cycle = 0.f;
    TWeakObjectPtr<USkeletalMeshComponent> Fur;
    FVector Lag = FVector::ZeroVector;
    FVector LagRate = FVector::ZeroVector;
};
