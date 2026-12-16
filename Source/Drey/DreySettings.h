#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "DreySettings.generated.h"

class APlayerController;
class SDreySettings;
class SWidget;

enum class EDreyBind : uint8 { Forward, Back, Left, Right, Jump, Sprint, Roll, Interact, Torch, Fire, Focus, Medkit, Reload, Kick, Count };

struct FDreyPreferences
{
    static constexpr int32 NumKeys = int32(EDreyBind::Count);
    FKey Keys[NumKeys];
    int32 Sensitivity = 100;
    int32 FocusSensitivity = 75;
    bool bInvertY = false;
    bool bInvertX = false;
    int32 FieldOfView = 85;
    int32 Shake = 35;
    bool bToggleSprint = false;
    int32 Fog = 2;
    bool bBlur = false;
    int32 Volume[4] = {100, 40, 100, 100};

    FDreyPreferences();
    static constexpr int32 PresetShadows(int32 Level) { return Level == 2 ? 1 : Level; }
    void Mix(UWorld* World) const;
    static const TCHAR* Action(int32 Index);
    static bool CanBind(FKey Key);
    static FString Label(FKey Key);
};

// One local player per game process. The saved profile follows that player across worlds.
UCLASS()
class UDreySettings : public UWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void Deinitialize() override;
    static void Open(APlayerController* PC, TSharedPtr<SWidget> ReturnFocus = nullptr);
    static bool IsOpen(const APlayerController* PC);
    static FString KeyLabel(const APlayerController* PC, EDreyBind Bind);
    const FDreyPreferences& Get() const { return Options; }
    void ApplyKeys(APlayerController* PC) const;
    void Commit(APlayerController* PC, const FDreyPreferences& NewOptions);
    void Close();

private:
    FDreyPreferences Options;
    TSharedPtr<SDreySettings> Menu;
};