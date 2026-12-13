#include "DreySettings.h"

#include "Audio/DreyAudio.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/IConsoleManager.h"
#include "Misc/ConfigCacheIni.h"

namespace
{
    constexpr auto DreySettingsSection = TEXT("Drey.Settings");
    constexpr const TCHAR* Channels[] = {TEXT("Master"), TEXT("Ambience"), TEXT("Music"), TEXT("SFX")};

    void ApplyFog(int32 Level)
    {
        // Keep the mission's visibility envelope. Change the volumetric grid resolution.
        static constexpr int32 Pixels[] = {24, 16, 12, 8};
        static constexpr int32 Slices[] = {32, 48, 64, 128};
        auto Set = [](const TCHAR* Name, int32 Value)
        {
            if (auto* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
            {
                Variable->Set(Value, ECVF_SetByGameSetting);
            }
        };
        Set(TEXT("r.VolumetricFog"), 1);
        Set(TEXT("r.VolumetricFog.GridPixelSize"), Pixels[Level]);
        Set(TEXT("r.VolumetricFog.GridSizeZ"), Slices[Level]);
    }

    void Profile(FDreyPreferences& P, bool Save)
    {
        auto Number = [Save](const TCHAR* Name, int32& Value, int32 Low, int32 High)
        {
            if (Save) GConfig->SetInt(DreySettingsSection, Name, Value, GGameUserSettingsIni);
            else if (GConfig->GetInt(DreySettingsSection, Name, Value, GGameUserSettingsIni))
                Value = FMath::Clamp(Value, Low, High);
        };
        auto Flag = [Save](const TCHAR* Name, bool& Value)
        {
            if (Save) GConfig->SetBool(DreySettingsSection, Name, Value, GGameUserSettingsIni);
            else GConfig->GetBool(DreySettingsSection, Name, Value, GGameUserSettingsIni);
        };

        Number(TEXT("Sensitivity"), P.Sensitivity, 5, 200);
        Number(TEXT("FocusSensitivity"), P.FocusSensitivity, 5, 200);
        Flag(TEXT("InvertY"), P.bInvertY);
        Flag(TEXT("InvertX"), P.bInvertX);
        Number(TEXT("FOV"), P.FieldOfView, 65, 110);
        Number(TEXT("Shake"), P.Shake, 0, 100);
        Flag(TEXT("ToggleSprint"), P.bToggleSprint);
        Number(TEXT("Fog"), P.Fog, 0, 3);
        Flag(TEXT("MotionBlur"), P.bBlur);
        for (int32 I = 0; I < UE_ARRAY_COUNT(Channels); ++I)
            Number(Channels[I], P.Volume[I], 0, 100);

        TSet<FKey> Used;
        for (int32 I = 0; I < P.NumKeys; ++I)
        {
            const FString Name = FString(TEXT("Bind.")) + P.Action(I);
            if (Save)
            {
                GConfig->SetString(DreySettingsSection, *Name, *P.Keys[I].ToString(), GGameUserSettingsIni);
                continue;
            }
            FString Value;
            if (GConfig->GetString(DreySettingsSection, *Name, Value, GGameUserSettingsIni))
            {
                P.Keys[I] = FKey(FName(*Value));
            }
            else if (Used.Contains(P.Keys[I]))
            {
                // Older profiles may already use a new action's default key. Preserve those bindings.
                const FDreyPreferences Defaults;
                for (const FKey& Fallback : Defaults.Keys)
                {
                    if (!Used.Contains(Fallback))
                    {
                        P.Keys[I] = Fallback;
                        break;
                    }
                }
            }
            if (P.CanBind(P.Keys[I])) Used.Add(P.Keys[I]);
        }
        if (Save)
        {
            GConfig->Flush(false, GGameUserSettingsIni);
        }
        else if (Used.Num() != P.NumKeys)
        {
            // An invalid or duplicate key in a hand-edited file must never strand an action.
            const FDreyPreferences Defaults;
            for (int32 I = 0; I < P.NumKeys; ++I) P.Keys[I] = Defaults.Keys[I];
        }
    }
}

FDreyPreferences::FDreyPreferences()
    : Keys{EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift,
        EKeys::LeftControl, EKeys::E, EKeys::F, EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::Q, EKeys::R}
{
}

const TCHAR* FDreyPreferences::Action(int32 Index)
{
    static constexpr const TCHAR* Names[] = {
        TEXT("Forward"), TEXT("Back"), TEXT("Left"), TEXT("Right"), TEXT("Jump"), TEXT("Sprint"),
        TEXT("Roll"), TEXT("Interact"), TEXT("Torch"), TEXT("Fire"), TEXT("Focus"), TEXT("Medkit"), TEXT("Reload")
    };
    static_assert(UE_ARRAY_COUNT(Names) == NumKeys);
    return Names[Index];
}

bool FDreyPreferences::CanBind(FKey Key)
{
    return Key.IsValid() && !Key.IsAnalog() && !Key.IsGamepadKey() && !Key.IsTouch() &&
        Key != EKeys::Escape && Key != EKeys::Tilde && Key != EKeys::AnyKey &&
        Key != EKeys::MouseScrollUp && Key != EKeys::MouseScrollDown && Key != EKeys::F11;
}

FString FDreyPreferences::Label(FKey Key)
{
    if (Key == EKeys::LeftMouseButton) return TEXT("LEFT MOUSE");
    if (Key == EKeys::RightMouseButton) return TEXT("RIGHT MOUSE");
    if (Key == EKeys::SpaceBar) return TEXT("SPACE");
    return Key.GetDisplayName().ToString().ToUpper();
}

void FDreyPreferences::Mix(UWorld* World) const
{
    DreyAudio::SetLevels(World, Volume[0] / 100.f, Volume[1] / 100.f, Volume[2] / 100.f, Volume[3] / 100.f);
}

void UDreySettings::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    Profile(Options, false);
}

void UDreySettings::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (World.GetNetMode() != NM_DedicatedServer)
    {
        ApplyFog(Options.Fog);
        Options.Mix(&World);
        UE_LOG(LogTemp, Display, TEXT("Drey profile FOV=%d invert=%d/%d interact=%s mix=%d/%d/%d/%d"),
            Options.FieldOfView, Options.bInvertX, Options.bInvertY, *KeyLabel(World.GetFirstPlayerController(), EDreyBind::Interact),
            Options.Volume[0], Options.Volume[1], Options.Volume[2], Options.Volume[3]);
    }
}

void UDreySettings::ApplyKeys(APlayerController* PC) const
{
    UPlayerInput* Input = PC->PlayerInput;
    if (!Input || !PC->IsLocalController()) return;
    for (auto& Axis : Input->AxisMappings)
    {
        if (Axis.AxisName == TEXT("MoveForward"))
            Axis.Key = Options.Keys[int32(Axis.Scale > 0 ? EDreyBind::Forward : EDreyBind::Back)];
        else if (Axis.AxisName == TEXT("MoveRight"))
            Axis.Key = Options.Keys[int32(Axis.Scale > 0 ? EDreyBind::Right : EDreyBind::Left)];
    }
    for (auto& Binding : Input->ActionMappings)
    {
        for (int32 I = int32(EDreyBind::Jump); I < Options.NumKeys; ++I)
        {
            if (Binding.ActionName == Options.Action(I)) Binding.Key = Options.Keys[I];
        }
    }
    Input->ForceRebuildingKeyMaps(false);
}

FString UDreySettings::KeyLabel(const APlayerController* PC, EDreyBind Bind)
{
    const auto* Settings = PC ? PC->GetWorld()->GetSubsystem<UDreySettings>() : nullptr;
    return FDreyPreferences::Label(Settings ? Settings->Options.Keys[int32(Bind)] : FDreyPreferences().Keys[int32(Bind)]);
}

void UDreySettings::Commit(APlayerController* PC, const FDreyPreferences& NewOptions)
{
    Options = NewOptions;
    Profile(Options, true);
    ApplyKeys(PC);
    ApplyFog(Options.Fog);
    Options.Mix(GetWorld());
}