#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BroodBody.generated.h"

class USkeletalMeshComponent;

// Local cosmetic only. Never keep the dead pawn, its controller or its materials alive.
UCLASS(Transient, NotPlaceable)
class ABroodBody final : public AActor
{
    GENERATED_BODY()

public:
    ABroodBody();
    static void Drop(USkeletalMeshComponent* Skin, float RevealCm = -1.f, FVector KickDirection = FVector::ZeroVector);

private:
    void StartFall(USkeletalMeshComponent& Skin, float RevealCm, FVector KickDirection);
    void Settle();

    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Falling;

    FTimerHandle SettleTimer;
    float HalfHeight = 0.f;
    float RollSign = 1.f;
};
