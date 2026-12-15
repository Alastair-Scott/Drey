#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "BroodAnimInstance.generated.h"

class UAnimSequence;
class USkeletalMeshComponent;

// The game still chooses the clip and its exact time. Blend from the last displayed
// pose, so an interrupted action never has to finish or be evaluated twice.
UCLASS(Transient)
class UBroodAnimInstance final : public UAnimSingleNodeInstance
{
    GENERATED_BODY()

public:
    void Seek(UAnimSequence* Clip, float Seconds, bool bLoop, bool bIdle = false, float VaultAir = 0.f);
    void Freeze(USkeletalMeshComponent& Source);

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
