#include "Modules/ModuleManager.h"

#include "Containers/Ticker.h"
#include "DreySettings.h"
#include "DynamicRHI.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/GameUserSettings.h"
#include "Misc/CoreDelegates.h"
#include "ShaderPipelineCache.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    // Allow for driver reservations on nominal 4, 6 and 8 GiB cards.
    constexpr int32 PresetCeiling(uint64 MiB, int64 Pixels)
    {
        if (MiB < 4608) return 0;
        if (MiB < 6656) return 1;
        if (MiB < 9216 || (MiB < 13312 && Pixels > 2560 * 1440)) return 2;
        return 3;
    }

    static_assert(PresetCeiling(8017, 2560 * 1440) == 2);
    static_assert(PresetCeiling(12288, 3840 * 2160) == 2);

    void ChooseGraphics()
    {
        auto* User = GEngine->GetGameUserSettings();
        const FIntPoint Size = User->GetScreenResolution();
        const int64 Pixels = int64(Size.X) * Size.Y;
        const uint64 MiB = GRHIGlobals.GpuInfo.DedicatedVideoMemory >> 20;
        const float Scale = FMath::Min(1.f, 1920.f * 1080.f / FMath::Max<int64>(1, Pixels));
        User->RunHardwareBenchmark(3, 1.f, Scale);
        // Unreal's shadow benchmark accounts for the slower of CPU and GPU.
        const int32 Level = FMath::Min(User->GetShadowQuality(), PresetCeiling(MiB, Pixels));
        User->SetOverallScalabilityLevel(Level);
        User->SetShadowQuality(FDreyPreferences::PresetShadows(Level));
        GConfig->SetInt(TEXT("Drey.Settings"), TEXT("Fog"), Level, GGameUserSettingsIni);
        User->ApplyHardwareBenchmarkResults();
        UE_LOG(LogTemp, Display, TEXT("Drey first run %dx%d VRAM=%llu MiB CPU=%.1f GPU=%.1f preset=%d shadows=%d"),
            Size.X, Size.Y, MiB, User->GetLastCPUBenchmarkResult(), User->GetLastGPUBenchmarkResult(), Level, User->GetShadowQuality());
    }

#if !UE_BUILD_SHIPPING
    // Unreal draws its VRAM warning on screen. Keep enough context in playtest logs too.
    bool SampleVideoMemory(float)
    {
        FRHIMemoryStats Stats;
        RHIGetMemoryStats(Stats);
        if (!Stats.BudgetLocal) return true;

        static uint64 PeakMiB = 0;
        static bool WasOver = false;
        const uint64 UsedMiB = Stats.UsedLocal >> 20;
        const bool Over = Stats.DemotedLocal > 0;
        if (UsedMiB >= PeakMiB + 256 || Over != WasOver)
        {
            UE_LOG(LogTemp, Display, TEXT("Drey VRAM used=%llu budget=%llu demoted=%llu MiB"),
                UsedMiB, Stats.BudgetLocal >> 20, Stats.DemotedLocal >> 20);
            PeakMiB = FMath::Max(PeakMiB, UsedMiB);
            WasOver = Over;
        }
        return true;
    }
#endif

    void FinishStartup()
    {
#if !UE_BUILD_SHIPPING
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(SampleVideoMemory), 1.f);
#endif
        UGameViewportClient* View = GEngine->GameViewport;
        const uint32 Pending = FShaderPipelineCache::NumPrecompilesRemaining();
        UE_LOG(LogTemp, Display, TEXT("Drey pipelines after intro: %u remaining"), Pending);
        if (!View || !Pending) return;

        TSharedPtr<STextBlock> Label;
        auto Screen = SNew(SBorder)
            .BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor::Black)
            .HAlign(HAlign_Center).VAlign(VAlign_Center)
            [
                SAssignNew(Label, STextBlock)
                .Font(FCoreStyle::GetDefaultFontStyle("Mono", 16))
                .ColorAndOpacity(FLinearColor::White)
            ];
        View->AddViewportWidgetContent(Screen, 10000);
        const bool Ignored = View->IgnoreInput();
        const bool Disabled = View->bDisableWorldRendering;
        View->SetIgnoreInput(true);
        View->bDisableWorldRendering = true;
        FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(View,
            [View, Screen, Label, Ignored, Disabled, Last = 0u, Changed = FPlatformTime::Seconds()](float) mutable
            {
                const uint32 Left = FShaderPipelineCache::NumPrecompilesRemaining();
                if (Left && Left != Last)
                {
                    Changed = FPlatformTime::Seconds();
                    Last = Left;
                    Label->SetText(FText::FromString(FString::Printf(TEXT("PREPARING SHADERS    %u LEFT"), Left)));
                }
                // A stalled driver must never strand the player on a loading screen.
                if (Left && FPlatformTime::Seconds() - Changed < 30.) return true;
                if (Left) { UE_LOG(LogTemp, Warning, TEXT("Drey continuing with %u pipelines pending"), Left); }
                else { UE_LOG(LogTemp, Display, TEXT("Drey pipelines ready")); }
                View->RemoveViewportWidgetContent(Screen);
                View->bDisableWorldRendering = Disabled;
                View->SetIgnoreInput(Ignored);
                return false;
            }));
    }
}

class FDreyModule final : public FDefaultGameModuleImpl
{
    void StartupModule() override
    {
        if (!FPlatformProperties::RequiresCookedData() || IsRunningCommandlet() || !FApp::CanEverRender()) return;

        // Check before UGameEngine writes defaults. Respect profiles from earlier playtests.
        int32 SavedQuality;
        if (!GConfig->GetInt(TEXT("ScalabilityGroups"), TEXT("sg.TextureQuality"), SavedQuality, GGameUserSettingsIni))
            FCoreDelegates::GetOnPostEngineInit().AddStatic(ChooseGraphics);
        FCoreDelegates::OnFEngineLoopInitComplete.AddStatic(FinishStartup);
    }
};

IMPLEMENT_PRIMARY_GAME_MODULE(FDreyModule, Drey, "Drey");
