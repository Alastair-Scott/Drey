#pragma once

#include "CoreMinimal.h"
#include "../DreyLoadout.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "DreyCrewAnimInstance.generated.h"

// Keep the existing single-node blend space and airborne clips as the base pose.
UCLASS(Transient)
class UDreyCrewAnimInstance : public UAnimSingleNodeInstance
{
    GENERATED_BODY()

public:
    void SetFittingPose(EDreyLoadout Kit, float Seconds);
    void SetKickPose(float Progress);
    void SetRollPose(const FVector& MeshDirection, float Progress);
    void SetCombatPose(EDreyLoadout Kit, float Weight, float Pitch, float Kick,
        float ReloadProgress, float ReloadWeight);

protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
