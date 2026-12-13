#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "DreyGameMode.generated.h"

UCLASS()
class DREY_API ADreyGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    ADreyGameMode();
    virtual void BeginPlay() override;
};
