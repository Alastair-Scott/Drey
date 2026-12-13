#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "DreyPlayerState.generated.h"

// One mission per world. Results follow the player through respawns.
UCLASS()
class DREY_API ADreyPlayerState : public APlayerState
{
    GENERATED_BODY()

public:
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    UPROPERTY(Replicated)
    int32 Kills = 0;

    UPROPERTY(Replicated)
    int32 SpecialKills = 0;

    UPROPERTY(Replicated)
    int32 MatriarchDamage = 0;
};
