#pragma once

#include "CoreMinimal.h"

class ACharacter;
class USkeletalMesh;
class USkeletalMeshComponent;

// Cosmetic state only. Attacks, reveals and vaults keep their replicated clocks.
struct FBroodMotion
{
    FTransform GroundPose(const ACharacter& Body, float Scale, bool bConform, float LiftCm = 0.f);
    float Advance(const ACharacter& Body, float StrideCm);
    void UpdateFur(USkeletalMeshComponent& Skin, USkeletalMesh* Hair, float LengthCm, float Amount = 1.f);

private:
    FVector FloorNormal = FVector::UpVector;
    float Cycle = 0.f;
    TWeakObjectPtr<USkeletalMeshComponent> Fur;
    FVector Lag = FVector::ZeroVector;
    FVector LagRate = FVector::ZeroVector;
};
