#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "DreyHUD.generated.h"

UCLASS()
class ADreyHUD : public AHUD
{
    GENERATED_BODY()

public:
    virtual void DrawHUD() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    TWeakObjectPtr<class ADreyHeavy> Matriarch;
    TSharedPtr<class SWidget> FlightLog;
    void ShowFlightLog(const class ADreyGameState& Game);
};
