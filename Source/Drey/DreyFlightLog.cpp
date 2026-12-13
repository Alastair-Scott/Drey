#include "DreyHUD.h"

#include "DreyGameState.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

namespace
{
    const FLinearColor LogInk = FLinearColor::FromSRGBColor(FColor(191, 230, 179));
    const FLinearColor LogPaper = FLinearColor::FromSRGBColor(FColor(5, 13, 7));
    const FLinearColor LogWarningTint = FLinearColor::FromSRGBColor(FColor(255, 140, 107));
    const FVector2f Sheet(1600, 900);

    class SDreyFlightLog final : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SDreyFlightLog) {}
        SLATE_END_ARGS()

        void Construct(const FArguments&, const ADreyGameState* State)
        {
            Mission = State;
            SetVisibility(EVisibility::HitTestInvisible);
            ForceVolatile(true);
        }

        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Sheet); }

        virtual int32 OnPaint(const FPaintArgs&, const FGeometry& View, const FSlateRect&,
            FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
        {
            const ADreyGameState* Game = Mission.Get();
            if (!Game)
            {
                return Layer;
            }
            const auto* Brush = FCoreStyle::Get().GetBrush("WhiteBrush");
            FSlateDrawElement::MakeBox(Out, Layer, View.ToPaintGeometry(), Brush, ESlateDrawEffect::None, LogPaper);
            const FVector2f Size(View.GetLocalSize());
            const float Scale = FMath::Min(Size.X / Sheet.X, Size.Y / Sheet.Y);
            const FGeometry Page = View.MakeChild(Sheet, FSlateLayoutTransform(Scale, (Size - Sheet * Scale) * .5f));
            const auto Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
            constexpr float Left = 74, Right = 1526;

            auto Label = [&](float X, float Y, FString Value, float Height, FLinearColor Colour,
                             bool AlignRight = false, float Limit = 1500.f)
            {
                auto Font = FCoreStyle::GetDefaultFontStyle("Mono", Height * .75f);
                FVector2f Extent(Measure->Measure(Value, Font));
                if (Extent.X > Limit)
                {
                    Font.Size *= Limit / Extent.X;
                    Extent = FVector2f(Measure->Measure(Value, Font));
                }
                const FVector2f Start(X - (AlignRight ? Extent.X : 0.f), Y - Extent.Y * .5f);
                FSlateDrawElement::MakeText(Out, Layer + 2, Page.ToPaintGeometry(Extent,
                    FSlateLayoutTransform(Start)), Value, Font, ESlateDrawEffect::None, Colour);
            };
            auto Rule = [&](float Y, bool Dashed = false)
            {
                const float Step = Dashed ? 16.f : Right - Left;
                for (float X = Left; X < Right; X += Step)
                {
                    const float Width = FMath::Min(Right - X, Dashed ? 9.f : Step);
                    FSlateDrawElement::MakeBox(Out, Layer + 1, Page.ToPaintGeometry(FVector2f(Width, 1.6f),
                        FSlateLayoutTransform(FVector2f(X,Y))), Brush, ESlateDrawEffect::None,
                        LogInk.CopyWithNewOpacity(Dashed ? .56f : .27f));
                }
            };

            const auto& Crew = Game->FlightLog;
            const int32 Count = Crew.Num();
            const FLinearColor White = FLinearColor::White;
            const bool Won = Game->bExtracted;
            const bool Met = Game->MatriarchBonus != EDreyBonus::Hidden;
            const bool Slain = Game->MatriarchBonus == EDreyBonus::Complete;
            Label(Left, 76, TEXT("ORBITAL > FLIGHT LOG"), 29, LogInk);
            Label(Right, 76, FString::Printf(TEXT("BLACKPINE    %02d:%02d"),
                Game->MissionSeconds / 60, Game->MissionSeconds % 60), 29, White, true);
            Label(Left, 183, Won ? FString::Printf(TEXT("%d/%d EXTRACTED"), Count, Count)
                : FString(TEXT("SQUAD LOST")), 66, Won ? White : LogWarningTint);
            Label(Right, 183, Won ? TEXT("CORE ONBOARD") : TEXT("CORE LOST"), 30, Won ? LogInk : LogWarningTint, true);

            const float Column = 984.f / FMath::Max(1, Count);
            Label(Left, 308, TEXT("UNIT"), 36, LogInk);
            for (int32 I = 0; I < Count; ++I)
            {
                FString Name = Crew[I].Name;
                if (Name.Len() > 14)
                {
                    Name = Name.Left(11) + TEXT("...");
                }
                Label(Right - (Count - 1 - I) * Column, 308, Name, 36, LogInk, true, Column - 16);
            }
            Rule(358);
            auto Row = [&](float Top, const TCHAR* Title, int32 FDreyFlightEntry::* Field)
            {
                int32 Peak = 0;
                int32 Total = 0;
                for (const auto& Entry : Crew)
                {
                    Peak = FMath::Max(Peak, Entry.*Field);
                    Total += Entry.*Field;
                }
                Label(Left, Top, Title, 37, White);
                for (int32 I = 0; I < Count; ++I)
                {
                    const int32 Value = Crew[I].*Field;
                    Label(Right - (Count - 1 - I) * Column, Top, FString::FromInt(Value), 39,
                        Value > 0 && Value == Peak ? LogInk : White, true);
                }
                Rule(Top + 50);
                return Total;
            };
            const int32 Kills = Row(410, TEXT("KILLS"), &FDreyFlightEntry::Kills);
            const int32 Specials = Row(512, TEXT("SPECIAL KILLS"), &FDreyFlightEntry::Specials);
            Label(Left, 720, FString::Printf(TEXT("%d %s / %d %s"), Kills,
                Kills == 1 ? TEXT("KILL") : TEXT("KILLS"), Specials,
                Specials == 1 ? TEXT("SPECIAL") : TEXT("SPECIALS")), 30, White);
            if (Met)
            {
                const int32 Damage = Row(614, TEXT("MATRIARCH DMG"), &FDreyFlightEntry::Damage);
                Label(Right, 720, FString::Printf(TEXT("%d / %d DMG"), Damage,
                    Game->MatriarchHealthAtSpawn), 30, White, true);
                Label(Left, 824, Slain ? TEXT("[+] MATRIARCH SLAIN") : TEXT("[-] MATRIARCH SURVIVED"),
                    33, Slain ? LogInk : LogWarningTint);
                Label(Right, 824, Slain ? TEXT("SQUAD BONUS") : TEXT("NO BONUS"), 33, LogInk, true);
            }
            else
            {
                Label(Left, 824, TEXT("SIGNAL LOST"), 33, LogWarningTint);
            }
            Rule(770, true);
            const int32 Remaining = FMath::Max(0, FMath::CeilToInt(Game->ReturnAt - Game->GetServerWorldTimeSeconds()));
            Label(Right, 878, FString::Printf(TEXT("RETURN TO ORBITAL   %02d"), Remaining), 20, LogInk, true);
            return Layer + 2;
        }

    private:
        TWeakObjectPtr<const ADreyGameState> Mission;
    };
}

void ADreyHUD::ShowFlightLog(const ADreyGameState& Game)
{
    UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
    if (FlightLog || !Viewport || Game.ReturnAt == 0 || !FSlateApplication::IsInitialized())
    {
        return;
    }
    FlightLog = SNew(SDreyFlightLog, &Game);
    Viewport->AddViewportWidgetContent(FlightLog.ToSharedRef(), 10);
    UE_LOG(LogTemp, Display, TEXT("Drey flight log crew=%d extracted=%d seconds=%d bonus=%d"),
        Game.FlightLog.Num(), Game.bExtracted, Game.MissionSeconds, int32(Game.MatriarchBonus));
}

void ADreyHUD::EndPlay(const EEndPlayReason::Type Reason)
{
    if (FlightLog)
    {
        if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
        {
            Viewport->RemoveViewportWidgetContent(FlightLog.ToSharedRef());
        }
        FlightLog.Reset();
    }
    Super::EndPlay(Reason);
}
