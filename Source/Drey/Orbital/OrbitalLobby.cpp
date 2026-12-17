#include "OrbitalGameMode.h"
#include "OrbitalStage.h"

#include "../DreySettings.h"
#include "../DreySteam.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "InputKeyEventArgs.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "UObject/ConstructorHelpers.h"
#include "Widgets/SLeafWidget.h"

namespace Orbital
{
    const FLinearColor Amber = FLinearColor::FromSRGBColor(FColor(255, 183, 71));
    const FLinearColor Ice = FLinearColor::FromSRGBColor(FColor(163, 239, 245));
    const FLinearColor White = FLinearColor::White;
    const FLinearColor Black = FLinearColor::Black;
    const FVector2f Board(1600, 900);
    const TCHAR* const Suits[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
    constexpr TCHAR Signal[] = TEXT("Station 09 has gone silent.");
    constexpr TCHAR Recovery[] = TEXT("Bring its archive core back to orbit.");
    const FKey LoadoutKeys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four };

    enum class EPanel { None, Brief, Friends, Loadout };
    enum EArt { Bridge, Bay, Crew, Descent };

    // Keep the artwork, text and hit regions in the board's original 1600 x 900 coordinates.
    FGeometry Frame(const FGeometry& View)
    {
        const FVector2f Size(View.GetLocalSize());
        const float Scale = FMath::Min(Size.X / Board.X, Size.Y / Board.Y);
        return View.MakeChild(Board, FSlateLayoutTransform(Scale, (Size - Board * Scale) * .5f));
    }

    struct FControl
    {
        FSlateRect Rect;
        FKey Key;
    };

    struct FScreen
    {
        FSlateWindowElementList& Out;
        FGeometry Geo;
        int32 Layer;
        TArray<FControl>& Controls;
        FVector2D Mouse;

        bool Control(float X, float Y, float W, float H, FKey Key)
        {
            const FSlateRect Rect(X, Y, X + W, Y + H);
            Controls.Add({ Rect, Key });
            return Rect.ContainsPoint(Mouse);
        }

        void Box(float X, float Y, float W, float H, FLinearColor Tint)
        {
            FSlateDrawElement::MakeBox(Out, ++Layer, Geo.ToPaintGeometry(FVector2f(W, H),
                FSlateLayoutTransform(FVector2f(X, Y))), FCoreStyle::Get().GetBrush("WhiteBrush"),
                ESlateDrawEffect::None, Tint);
        }

        void Line(float X, float Y, float X2, float Y2, float Width, FLinearColor Tint)
        {
            FSlateDrawElement::MakeLines(Out, ++Layer, Geo.ToPaintGeometry(),
                TArray<FVector2f>{ { X, Y }, { X2, Y2 } }, ESlateDrawEffect::None, Tint, true, Width);
        }

        // Anchor is the fraction of the label to the left of X. Y is the vertical centre.
        void Text(float X, float Y, const FString& Value, float Size, FLinearColor Color = White,
            float Anchor = 0, float MaxWidth = 1600, bool bBold = true)
        {
            auto Font = FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size * .75f);
            const auto Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
            FVector2f Extent(Measure->Measure(Value, Font));
            if (Extent.X > MaxWidth)
            {
                Font.Size *= MaxWidth / Extent.X;
                Extent = FVector2f(Measure->Measure(Value, Font));
            }
            const FVector2f Pos(X - Extent.X * Anchor, Y - Extent.Y * .5f);
            FSlateDrawElement::MakeText(Out, ++Layer, Geo.ToPaintGeometry(Extent, FSlateLayoutTransform(Pos)),
                Value, Font, ESlateDrawEffect::None, Color);
        }

        void Action(float X, float Y, float W, FKey Key, const FString& Label)
        {
            const bool bActive = Key.IsValid();
            const bool bHover = bActive && Control(X, Y, W, 70, Key);
            const FLinearColor Color = bActive ? (bHover ? White : Amber) : Black.CopyWithNewOpacity(.85f);
            Box(X, Y, W, 52, Color);
            Box(X, Y + 52, W - 18, 18, Color);
            for (int32 I = 0; I < 18; ++I)
            {
                Box(X + W - 18, Y + 52 + I, 18 - I, 1, Color);
            }
            Text(X + 23, Y + 35, Label, 27, bActive ? Black : Ice, 0, W - 88);
            if (bActive)
            {
                for (float Offset : { W - 52, W - 38 })
                {
                    Line(X + Offset, Y + 25, X + Offset + 9, Y + 35, 4, Black);
                    Line(X + Offset, Y + 45, X + Offset + 9, Y + 35, 4, Black);
                }
            }
        }

        void Link(float X, float Y, float W, FKey Key, const FString& Label)
        {
            const bool bHot = Control(X - 8, Y - 25, W, 50, Key);
            Text(X, Y, Label, 22, bHot ? Amber : White, 0, W - 12);
        }

        void Backdrop(const FSlateBrush& Brush, bool bLive)
        {
            if (!bLive && Brush.GetResourceObject())
            {
                FSlateDrawElement::MakeBox(Out, ++Layer, Geo.ToPaintGeometry(), &Brush);
            }
            FSlateDrawElement::MakeGradient(Out, ++Layer, Geo.ToPaintGeometry(), {
                FSlateGradientStop(FVector2f(0, 0), Black.CopyWithNewOpacity(.94f)),
                FSlateGradientStop(FVector2f(0, 207), FLinearColor::Transparent),
                FSlateGradientStop(FVector2f(0, 585), FLinearColor::Transparent),
                FSlateGradientStop(FVector2f(0, 801), Black.CopyWithNewOpacity(.75f)),
                FSlateGradientStop(FVector2f(0, 900), Black.CopyWithNewOpacity(.98f))
            }, Orient_Horizontal);
        }

        void Brand()
        {
            Line(58, 78, 69, 47, 10, Amber);
            Line(74, 78, 85, 47, 10, Amber);
            Text(102, 62, TEXT("DREY"), 41);
        }

        void Navigation()
        {
            Box(54, 775, 1492, 1, White.CopyWithNewOpacity(.32f));
            Link(55, 835, 207, EKeys::L, TEXT("[ L ]  LOADOUT"));
            Link(269, 835, 178, EKeys::M, TEXT("[ M ]  BRIEF"));
            Link(450, 835, 195, EKeys::F, TEXT("[ F ]  FRIENDS"));
            Link(649, 835, 232, EKeys::Escape, TEXT("[ ESC ]  SETTINGS"));
        }

        void Chart(const AOrbitalGameState& State, int32 Mine, const FString& Connection);
        void Pods(const AOrbitalGameState& State, int32 Mine);
        void Loadout(const FOrbitalSeat& Seat, const AOrbitalController* PC);
        void Overlay(EPanel Panel, bool bListen, const UDreySteam& Steam, bool bFull);
    };

    void FScreen::Chart(const AOrbitalGameState& State, int32 Mine, const FString& Connection)
    {
        const bool bHost = State.Seats[Mine].bHost;
        Text(1545, 62, Connection, 20, White, 1);
        // Keep the chart clear. Mission details and crew grow up from the lower corners.
        FSlateDrawElement::MakeGradient(Out, ++Layer, Geo.ToPaintGeometry(), {
            FSlateGradientStop(FVector2f(0, 0), Black.CopyWithNewOpacity(.79f)),
            FSlateGradientStop(FVector2f(420, 0), FLinearColor::Transparent),
            FSlateGradientStop(FVector2f(1170, 0), FLinearColor::Transparent),
            FSlateGradientStop(FVector2f(1600, 0), Black.CopyWithNewOpacity(.79f))
        }, Orient_Vertical);
        Text(55, 562, TEXT("01   /   RECOVERY"), 20, Amber);
        Text(52, 609, TEXT("BLACKPINE"), 50, White, 0, 318);
        Text(55, 657, Signal, 22, White, 0, 390, false);
        Text(55, 687, Recovery, 22, White, 0, 390, false);
        Text(55, 735, TEXT("12-15 MIN    /    THREAT  II"), 19, Ice);

        const bool bMarker = bHost && Control(975, 350, 118, 118, EKeys::Enter);
        const bool bLabel = bHost && Control(1100, 247, 260, 70, EKeys::Enter);
        const bool bHot = bMarker || bLabel;
        const FLinearColor Mark = bHot ? White : Amber;
        const FVector2f Centre(1032, 408);
        TArray<FVector2f> Ring;
        for (int I = 0; I <= 48; ++I)
        {
            const float Angle = I * UE_TWO_PI / 48.f;
            Ring.Add(Centre + FVector2f(FMath::Cos(Angle), FMath::Sin(Angle)) * 29.f);
        }
        FSlateDrawElement::MakeLines(Out, ++Layer, Geo.ToPaintGeometry(), MoveTemp(Ring),
            ESlateDrawEffect::None, Mark, true, 2);
        for (float D : { -1.f, 1.f })
        {
            Line(1032 + 44 * D, 408, 1032 + 19 * D, 408, 4, Mark);
            Line(1032, 408 + 44 * D, 1032, 408 + 19 * D, 4, Mark);
        }
        Line(1052, 386, 1130, 303, 3, Mark);
        Line(1130, 303, 1296, 303, 2, Mark);
        Text(1130, 279, TEXT("BLACKPINE"), 25, bHot ? Amber : White);

        const int32 Occupied = State.CrewCount();
        const bool bVacant = Occupied < State.Capacity;
        const float Left = 1236;
        float Y = 735 - Occupied*51 - (bVacant ? 48 : 0);
        Text(1545, Y, FString::Printf(TEXT("CREW    %02d / 04"), Occupied), 20, Ice, 1);
        for (int32 I = 0; I < State.Seats.Num(); ++I)
        {
            const auto& Seat = State.Seats[I];
            if (!Seat.IsOccupied()) continue;
            Y += 51;
            Box(Left, Y - 26, 309, 1, White.CopyWithNewOpacity(.32f));
            Text(Left, Y, I == Mine ? FString(TEXT("YOU")) : Seat.Name.Left(16), 21, White, 0, 130);
            Text(1545, Y, Seat.bHost ? FString(TEXT("HOST   /   ")) + Suits[I] : FString(Suits[I]),
                18, Seat.bHost ? Amber : Ice, 1, 170);
        }
        if (bVacant)
        {
            const bool bHover = Control(Left, 711, 309, 47, EKeys::F);
            Text(1545, 735, TEXT("+   INVITE FRIEND"), 20, bHover ? White : Amber, 1);
        }
        Navigation();
        Action(1196, 800, 350, bHost ? EKeys::Enter : FKey(), bHost ? TEXT("[ ENTER ]  DROP BAY") : TEXT("AWAITING HOST"));
    }

    void FScreen::Pods(const AOrbitalGameState& State, int32 Mine)
    {
        const auto& Me = State.Seats[Mine];
        int32 ReadyCount = 0;
        Text(800, 62, TEXT("BLACKPINE    /    DROP BAY"), 24, White, .5f);
        Text(800, 101, FString(Signal) + TEXT(" ") + Recovery, 22, White, .5f, 850, false);
        for (int32 I = 0; I < State.Seats.Num(); ++I)
        {
            const auto& Seat = State.Seats[I];
            const float X = PodCentres[I];
            const bool bMe = I == Mine;
            const bool bHot = (bMe || !Seat.IsOccupied()) &&
                Control(X-151, 127, 302, 630, bMe ? EKeys::R : EKeys::F);
            const FLinearColor Accent = bHot ? White : bMe ? Amber : Ice;
            if (!Seat.IsOccupied())
            {
                Text(X, 717, bHot ? TEXT("+  INVITE FRIEND") : TEXT("+  OPEN POD"), 21,
                    bHot ? Amber : White, .5f, 274);
                continue;
            }
            ReadyCount += Seat.bReady;
            Box(X-131, 683, 262, 2, Accent);
            const FString Pilot = bMe ? FString(TEXT("YOU")) : Seat.Name.Left(14);
            Text(X, 708, Pilot + TEXT("   /   ") + Suits[I], 23, Accent, .5f, 275);
            const FString Status = Seat.bReady ? TEXT("READY") : TEXT("WAITING");
            Text(X, 740, FString(DreyKit::Role(Seat.Loadout)) + TEXT("   /   ") + Status,
                18, Seat.bReady ? Ice : White, .5f, 274);
        }
        Text(1545, 62, FString::Printf(TEXT("%d / %d    READY"), ReadyCount, State.CrewCount()), 22, Ice, 1);
        Navigation();
        if (!Me.bReady)
        {
            Action(1196, 800, 350, EKeys::R, TEXT("[ R ]  READY UP"));
        }
        else if (Me.bHost && State.CanLaunch())
        {
            Link(972, 835, 215, EKeys::R, TEXT("[ R ]  UNREADY"));
            Action(1196, 800, 350, EKeys::Enter, TEXT("[ ENTER ]  LAUNCH"));
        }
        else
        {
            Link(972, 835, 215, EKeys::R, TEXT("[ R ]  UNREADY"));
            Action(1196, 800, 350, FKey(), ReadyCount < State.CrewCount() ? TEXT("AWAITING CREW") : TEXT("AWAITING HOST"));
        }
        if (!State.LaunchError.IsEmpty())
        {
            Box(450, 592, 700, 58, Black);
            Text(800, 621, State.LaunchError, 24, Amber, .5f, 660);
        }
    }

    void FScreen::Loadout(const FOrbitalSeat& Seat, const AOrbitalController* PC)
    {
        // The local pilot retains the same suit through every role change.
        FSlateDrawElement::MakeGradient(Out, ++Layer, Geo.ToPaintGeometry(), {
            FSlateGradientStop(FVector2f(630, 0), FLinearColor::Transparent),
            FSlateGradientStop(FVector2f(875, 0), Black.CopyWithNewOpacity(.9f)),
            FSlateGradientStop(FVector2f(1600, 0), Black)
        }, Orient_Vertical);
        Brand();
        const int32 Mine = PC->SeatIndex;
        Text(55, 725, FString::Printf(TEXT("POD  %02d"), Mine+1), 21, Amber);
        Text(52, 775, Suits[Mine], 53);
        Text(55, 834, FString(TEXT("EQUIPPED    /    ")) + DreyKit::Role(Seat.Loadout), 21, Ice);
        Text(891, 135, TEXT("LOADOUT"), 50);
        Text(893, 195, TEXT("Crew members can share a role."), 22, White, 0, 600, false);

        for (int32 I = 0; I < int32(UE_ARRAY_COUNT(LoadoutKeys)); ++I)
        {
            const EDreyLoadout Kit = EDreyLoadout(I);
            const bool bEquipped = Kit == Seat.Loadout;
            const float Y = 292 + 109 * I;
            const bool bHover = Control(890, Y-54, 628, 108, LoadoutKeys[I]);
            const FLinearColor Accent = bEquipped || bHover ? Amber : White;
            Box(890, Y-54, 628, 1, White.CopyWithNewOpacity(.33f));
            if (bEquipped || bHover)
            {
                Box(890, Y-36, 4, 72, Accent);
            }
            FString Equipment = DreyKit::Weapon(Kit);
            if (Kit == EDreyLoadout::Medic)
            {
                Equipment += FString::Printf(TEXT(" + MEDKIT [ %s ]"), *UDreySettings::KeyLabel(PC, EDreyBind::Medkit));
            }
            Text(915, Y, FString::Printf(TEXT("[ %d ]"), I + 1), 23, Accent);
            Text(998, Y-15, DreyKit::Role(Kit), 28, Accent);
            Text(998, Y+18, Equipment, 19, White, 0, 392, false);
            if (bEquipped || bHover)
            {
                Text(1515, Y, bEquipped ? TEXT("EQUIPPED") : TEXT("SELECT"), 18, Accent, 1);
            }
        }
        Box(890, 673, 628, 1, White.CopyWithNewOpacity(.33f));
        if (Seat.bReady)
        {
            Text(890, 721, TEXT("Changing role clears your ready status."), 20, Amber, 0, 630, false);
        }
        Action(1196, 800, 350, EKeys::Escape, TEXT("[ ESC ]  BACK"));
    }

    void FScreen::Overlay(EPanel Panel, bool bListen, const UDreySteam& Steam, bool bFull)
    {
        Controls.Reset();
        Box(0, 0, 1600, 900, Black.CopyWithNewOpacity(.65f));
        Box(383, 227, 834, 446, Black.CopyWithNewOpacity(.96f));
        Box(383, 227, 6, 446, Amber);
        if (Panel == EPanel::Brief)
        {
            Text(438, 287, TEXT("01    /    RECOVERY    /    FOREST MOON    /    HEAVY FOG"), 22, Amber);
            Text(438, 353, TEXT("BLACKPINE"), 50);
            Text(438, 422, TEXT("Station 09 missed its morning check-in."), 25, White, 0, 726, false);
            Text(438, 459, TEXT("The research team hasn't answered since."), 25, White, 0, 726, false);
            Text(438, 519, TEXT("Recover the archive core and bring it back to orbit."), 25, White, 0, 726);
            Text(438, 556, TEXT("Expect poor visibility."), 25, White, 0, 726, false);
        }
        else if (Steam.Online() || Steam.Party() != UDreySteam::EParty::Solo)
        {
            using Party = UDreySteam::EParty;
            const Party Mode = Steam.Party();
            Text(438, 287, TEXT("FRIENDS    /    STEAM PLAYTEST"), 22, Amber);
            Text(438, 351, Mode == Party::Host ? TEXT("Your crew") :
                Mode == Party::Guest ? TEXT("Crew joined") : TEXT("Play with friends"), 43);
            Text(438, 410, Steam.Status().IsEmpty() ? TEXT("Host a four-player lobby or accept a Steam invite.") :
                Steam.Status(), 23, White, 0, 732, false);
            Text(438, 453, TEXT("Launch Drey first. Steam shows this test as Spacewar."), 21, Ice, 0, 732, false);
            if (Mode == Party::Solo)
                Action(438, 505, 378, EKeys::H, TEXT("[ H ]   HOST LOBBY"));
            if (Mode == Party::Host)
                Action(438, 505, 378, bFull ? FKey() : EKeys::I, bFull ? TEXT("CREW FULL") : TEXT("[ I ]   INVITE FRIENDS"));
            if (Mode == Party::Host || Mode == Party::Guest)
                Link(850, 540, 315, EKeys::X, Mode == Party::Host ? TEXT("[ X ]   CLOSE LOBBY") : TEXT("[ X ]   LEAVE CREW"));
        }
        else
        {
            Text(438, 287, TEXT("FRIENDS    /    OFFLINE"), 22, Amber);
            Text(438, 353, TEXT("Steam invites unavailable"), 43);
            Text(438, 425, bListen ? TEXT("Direct IP   /   Share the host's LAN address with friends.") :
                TEXT("For invites, sign in to Steam and relaunch Drey."), 24);
            Text(438, 473, TEXT("On another PC, use the game console to join."), 24);
            Text(438, 526, TEXT("open <host IP>:7777     /     Same PC: open 127.0.0.1:7777"), 23, Ice);
            Text(438, 574, TEXT("Use a trusted network. No friends-only access control."), 21, White, 0, 735, false);
        }
        Link(438, 626, 210, EKeys::Escape, TEXT("[ ESC ]   BACK"));
    }

    class SLobby final : public SLeafWidget
    {
    public:
        SLATE_BEGIN_ARGS(SLobby) {}
        SLATE_END_ARGS()

        void Construct(const FArguments&, AOrbitalController* Player, const TArray<TObjectPtr<UTexture2D>>& Images)
        {
            Owner = Player;
            for (UTexture2D* Image : Images)
            {
                auto& Brush = Brushes.AddDefaulted_GetRef();
                Brush.DrawAs = ESlateBrushDrawType::Image;
                Brush.SetResourceObject(Image);
            }
            Stage.Build(*Player);
            ForceVolatile(true);
        }

        void UpdateStage(AOrbitalController& Player, const AOrbitalGameState& State)
        {
            Stage.Update(Player, State, Panel == EPanel::Loadout);
        }

        void CloseStage()
        {
            Stage.Close();
        }

        virtual bool SupportsKeyboardFocus() const override { return true; }
        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Board); }

        virtual int32 OnPaint(const FPaintArgs&, const FGeometry& View, const FSlateRect&,
            FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle&, bool) const override
        {
            Controls.Reset();
            const auto* PC = Owner.Get();
            const auto* State = PC ? PC->GetWorld()->GetGameState<AOrbitalGameState>() : nullptr;
            const bool bValid = State && State->Seats.IsValidIndex(PC->SeatIndex);
            const bool bPreview = Panel == EPanel::Loadout && State && State->Phase != EOrbitalPhase::Descent;
            const bool bBoarding = bValid && FStage::IsBoarding(*State);
            const bool bLive = bValid && Stage.CanShow(bPreview || bBoarding ? EOrbitalPhase::Bay : State->Phase);
            if (!bLive)
            {
                FSlateDrawElement::MakeBox(Out, LayerId, View.ToPaintGeometry(),
                    FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Black);
            }
            if (!bValid)
            {
                return LayerId;
            }

            const FGeometry Geo = Frame(View);
            FScreen Screen{ Out, Geo, LayerId, Controls, Geo.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos()) };
            if (bBoarding)
            {
                Screen.Backdrop(Brushes[Bay], bLive);
                const double Left = State->LandAt - State->GetServerWorldTimeSeconds() - State->DropSeconds;
                Screen.Text(55, 808, FString::Printf(TEXT("POD %02d    /    %s"), PC->SeatIndex+1,
                    Suits[PC->SeatIndex]), 24, Amber);
                Screen.Text(1545, 808, Left > .82 ? TEXT("BOARDING") : TEXT("SEALING HATCH"), 25, White, 1);
                Screen.Box(0, 0, 1600, 900, Black.CopyWithNewOpacity(1-FMath::Clamp(Left*9, 0., 1.)));
                return Screen.Layer;
            }
            if (State->Phase == EOrbitalPhase::Descent)
            {
                Screen.Backdrop(Brushes[Descent], bLive);
                const float Remaining = FMath::Clamp(float(State->LandAt - State->GetServerWorldTimeSeconds()),
                    0.f, State->DropSeconds);
                Screen.Text(55, 761, TEXT("BLACKPINE    /    01"), 22, Amber);
                Screen.Text(55, 811, TEXT("POD HOLLOW"), 43);
                Screen.Text(1545, 811, FString::Printf(TEXT("DESCENT    00:%02d"), FMath::CeilToInt(Remaining)),
                    25, White, 1);
                Screen.Box(55, 854, 1490, 5, White.CopyWithNewOpacity(.25f));
                Screen.Box(55, 854, 1490 * (1 - Remaining / State->DropSeconds), 5, Amber);
                Screen.Box(0, 0, 1600, 900, Black.CopyWithNewOpacity(1 - FMath::Clamp(Remaining * 2, 0.f, 1.f)));
                return Screen.Layer;
            }

            if (Panel == EPanel::Loadout)
            {
                Screen.Backdrop(Brushes[Crew], bLive);
                Screen.Loadout(State->Seats[PC->SeatIndex], PC);
                return Screen.Layer;
            }

            const bool bChart = State->Phase == EOrbitalPhase::Chart;
            const bool bListen = PC->GetNetMode() != NM_Standalone;
            const auto* Steam = PC->GetGameInstance()->GetSubsystem<UDreySteam>();
            const bool bOnline = Steam->Online();
            Screen.Backdrop(Brushes[bChart ? Bridge : Bay], bLive);
            Screen.Brand();
            if (bChart)
            {
                const FString Connection = bOnline
                    ? (bListen ? TEXT("STEAM    /    FRIENDS ONLY") : TEXT("SOLO    /    STEAM ONLINE"))
                    : (bListen ? TEXT("DIRECT IP    /    STEAM OFFLINE") : TEXT("SOLO    /    STEAM OFFLINE"));
                Screen.Chart(*State, PC->SeatIndex, Connection);
            }
            else
            {
                Screen.Pods(*State, PC->SeatIndex);
            }
            if (Panel != EPanel::None)
            {
                Screen.Overlay(Panel, bListen, *Steam, State->CrewCount() >= State->Capacity);
            }
            else if (!Steam->Status().IsEmpty() && Steam->Party() != UDreySteam::EParty::Host &&
                Steam->Party() != UDreySteam::EParty::Guest)
            {
                Screen.Text(800, 166, Steam->Status(), 23, Amber, .5f, 920);
            }
            return Screen.Layer;
        }

        virtual FReply OnMouseButtonDown(const FGeometry& View, const FPointerEvent& Event) override
        {
            if (Event.GetEffectingButton() == EKeys::LeftMouseButton)
            {
                const FVector2D Point = Frame(View).AbsoluteToLocal(Event.GetScreenSpacePosition());
                for (const FControl& Control : Controls)
                {
                    if (Control.Rect.ContainsPoint(Point))
                    {
                        Activate(Control.Key);
                        break;
                    }
                }
            }
            // Activate may have just moved focus to Settings.
            if (auto* PC = Owner.Get(); PC && UDreySettings::IsOpen(PC))
            {
                return FReply::Handled();
            }
            return FReply::Handled().SetUserFocus(AsShared());
        }

        virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& Event) override
        {
            return !Event.IsRepeat() && Activate(Event.GetKey()) ? FReply::Handled() : FReply::Unhandled();
        }

        bool Activate(FKey Key)
        {
            auto* PC = Owner.Get();
            const auto* State = PC ? PC->GetWorld()->GetGameState<AOrbitalGameState>() : nullptr;
            if (!State || State->Phase == EOrbitalPhase::Descent || !State->Seats.IsValidIndex(PC->SeatIndex))
            {
                return false;
            }
            if (UDreySettings::IsOpen(PC))
            {
                return false;
            }
            if (Key == EKeys::Escape)
            {
                if (Panel != EPanel::None)
                {
                    Panel = EPanel::None;
                }
                else
                {
                    UDreySettings::Open(PC, AsShared());
                }
            }
            else if (Key == EKeys::L || Key == EKeys::F || Key == EKeys::M)
            {
                const auto Next = Key == EKeys::L ? EPanel::Loadout : Key == EKeys::F ? EPanel::Friends : EPanel::Brief;
                Panel = Panel == Next ? EPanel::None : Next;
            }
            else if (Panel == EPanel::Loadout)
            {
                for (int32 I = 0; I < int32(UE_ARRAY_COUNT(LoadoutKeys)); ++I)
                {
                    if (Key == LoadoutKeys[I])
                    {
                        PC->OrbitalLoadout(I + 1);
                        return true;
                    }
                }
                return false;
            }
            else if (Panel == EPanel::Friends)
            {
                auto* Steam = PC->GetGameInstance()->GetSubsystem<UDreySteam>();
                if (Key == EKeys::H) Steam->Host();
                else if (Key == EKeys::I && State->CrewCount() < State->Capacity) Steam->Invite();
                else if (Key == EKeys::X) Steam->Leave();
                else return false;
            }
            else if (Panel != EPanel::None)
            {
                return false;
            }
            else if (Key == EKeys::R && State->Phase == EOrbitalPhase::Bay)
            {
                PC->OrbitalReady();
            }
            else if (Key == EKeys::Enter && State->Seats[PC->SeatIndex].bHost)
            {
                if (State->Phase == EOrbitalPhase::Chart)
                {
                    PC->OrbitalSelect();
                }
                else if (State->CanLaunch())
                {
                    PC->OrbitalLaunch();
                }
            }
            else
            {
                return false;
            }
            return true;
        }

    private:
        FStage Stage;
        TWeakObjectPtr<AOrbitalController> Owner;
        TArray<FSlateBrush> Brushes;
        mutable TArray<FControl> Controls;
        EPanel Panel = EPanel::None;
    };
}

AOrbitalController::AOrbitalController()
{
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
    ProjectionPlane = Plane.Object;
}

void AOrbitalController::OrbitalFriends()
{
    if (Lobby) Lobby->Activate(EKeys::F);
}

void AOrbitalController::OrbitalHost()
{
    if (GetLocalPlayer()) GetGameInstance()->GetSubsystem<UDreySteam>()->Host();
}

void AOrbitalController::OrbitalLeave()
{
    if (GetLocalPlayer()) GetGameInstance()->GetSubsystem<UDreySteam>()->Leave();
}

void AOrbitalController::ReceivedPlayer()
{
    Super::ReceivedPlayer();
    UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
    if (!GetLocalPlayer() || !Viewport || Lobby.IsValid() || !FSlateApplication::IsInitialized())
    {
        return;
    }

    for (const TCHAR* Name : { TEXT("bridge"), TEXT("bay"), TEXT("crew"), TEXT("descent") })
    {
        const FString Path = FString::Printf(TEXT("/Game/Orbital/Art/%s.%s"), Name, Name);
        Art.Add(LoadObject<UTexture2D>(nullptr, *Path));
    }
    Lobby = SNew(Orbital::SLobby, this, Art);
    Viewport->AddViewportWidgetContent(Lobby.ToSharedRef(), 10);
    bShowMouseCursor = true;
    SetInputMode(FInputModeGameAndUI().SetWidgetToFocus(Lobby).SetHideCursorDuringCapture(false)
        .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
}

void AOrbitalController::PlayerTick(float DeltaTime)
{
    Super::PlayerTick(DeltaTime);
    if (Lobby)
    {
        if (const auto* State = GetWorld()->GetGameState<AOrbitalGameState>())
        {
            Lobby->UpdateStage(*this, *State);
        }
    }
}

bool AOrbitalController::InputKey(const FInputKeyEventArgs& Params)
{
    // Closing the console can return focus to the viewport instead of the lobby.
    if (Lobby.IsValid() && Params.Event == IE_Pressed && !UDreySettings::IsOpen(this) && Lobby->Activate(Params.Key))
    {
        return true;
    }
    return Super::InputKey(Params);
}

void AOrbitalController::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Lobby.IsValid())
    {
        if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
        {
            Viewport->RemoveViewportWidgetContent(Lobby.ToSharedRef());
            SetInputMode(FInputModeGameOnly());
        }
        bShowMouseCursor = false;
        Lobby->CloseStage();
        Lobby.Reset();
    }
    Super::EndPlay(Reason);
}
