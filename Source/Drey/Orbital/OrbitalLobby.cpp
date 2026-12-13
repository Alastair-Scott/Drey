#include "OrbitalGameMode.h"

#include "../DreySettings.h"
#include "../DreySteam.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "InputKeyEventArgs.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

namespace Orbital
{
    const FLinearColor Amber = FLinearColor::FromSRGBColor(FColor(255, 183, 71));
    const FLinearColor Ice = FLinearColor::FromSRGBColor(FColor(163, 239, 245));
    const FLinearColor White = FLinearColor::White;
    const FLinearColor Black = FLinearColor::Black;
    const FVector2f Board(1600, 900);
    const TCHAR* const Suits[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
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

        void Backdrop(const FSlateBrush& Brush)
        {
            if (Brush.GetResourceObject())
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
            Line(62, 92, 77, 52, 13, Amber);
            Line(82, 92, 97, 52, 13, Amber);
            Text(117, 72, TEXT("DREY"), 54);
        }

        void Chart(const AOrbitalGameState& State, int32 Mine, const FString& Connection);
        void Pods(const AOrbitalGameState& State, int32 Mine);
        void Loadout(EDreyLoadout Equipped, const APlayerController* PC);
        void Overlay(EPanel Panel, bool bListen, const UDreySteam& Steam, bool bFull);
    };

    FString ReadyLabel(const FOrbitalSeat& Seat)
    {
        if (Seat.bHost)
        {
            return Seat.bReady ? TEXT("HOST  /  READY") : TEXT("HOST");
        }
        return Seat.bReady ? TEXT("READY") : TEXT("WAITING");
    }

    void FScreen::Chart(const AOrbitalGameState& State, int32 Mine, const FString& Connection)
    {
        const bool bHost = State.Seats[Mine].bHost;
        Text(1540, 76, Connection, 22, White, 1);
        Box(0, 250, 424, 410, Black.CopyWithNewOpacity(.74f));
        Box(0, 250, 6, 410, Amber);
        Text(50, 301, TEXT("01    /    RECOVERY"), 21, Amber);
        Text(48, 354, TEXT("BLACKPINE"), 58, White, 0, 350);
        Text(50, 410, TEXT("Station 09 has gone silent."), 25, White, 0, 350, false);
        Text(50, 446, TEXT("Retrieve the archive core."), 25, White, 0, 350, false);
        Box(50, 494, 326, 2, White.CopyWithNewOpacity(.44f));
        Text(50, 534, TEXT("FOREST MOON"), 22, Ice);
        Text(50, 572, TEXT("Heavy fog   /   12-15 min"), 24, White, 0, 350, false);
        Text(50, 613, TEXT("Threat    II  /  III"), 22);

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
        Box(1027, 403, 10, 10, Mark);
        Line(1052, 386, 1130, 303, 3, Mark);
        Line(1130, 303, 1345, 303, 3, Mark);
        Text(1132, 277, TEXT("BLACKPINE"), 27, bHot ? Amber : White);

        Box(1190, 426, 410, 300, Black.CopyWithNewOpacity(.82f));
        Text(1220, 464, FString::Printf(TEXT("CREW    %02d / 04"), State.CrewCount()), 23, Ice);
        for (int32 I = 0; I < State.Seats.Num(); ++I)
        {
            const auto& Seat = State.Seats[I];
            const float Y = 520 + I * 56;
            Box(1220, Y - 28, 323, 2, White.CopyWithNewOpacity(.38f));
            if (Seat.IsOccupied())
            {
                Text(1220, Y - 9, Suits[I], 21);
                Text(1220, Y + 13, DreyKit::Role(Seat.Loadout), 15, Ice);
                Text(1320, Y, I == Mine ? FString(TEXT("YOU")) : Seat.Name.Left(10), 17, White, 0, 113);
                Text(1543, Y, ReadyLabel(Seat), 19, Ice, 1, 98);
            }
            else
            {
                const bool bInvite = Control(1200, Y - 27, 370, 54, EKeys::F);
                Text(1220, Y, TEXT("+   INVITE FRIEND"), 22, bInvite ? Amber : White);
                Text(1543, Y, TEXT("OPEN"), 19, Amber, 1);
            }
        }
        Link(55, 823, 206, EKeys::L, TEXT("[ L ]   LOADOUT"));
        Link(275, 823, 265, EKeys::M, TEXT("[ M ]   MISSION BRIEF"));
        Link(570, 823, 195, EKeys::F, TEXT("[ F ]   FRIENDS"));
        Link(790, 823, 225, EKeys::Escape, TEXT("[ ESC ]   SETTINGS"));
        Action(1250, 784, 290, bHost ? EKeys::Enter : FKey(), bHost ? TEXT("DROP BAY") : TEXT("AWAITING HOST"));
    }

    void FScreen::Pods(const AOrbitalGameState& State, int32 Mine)
    {
        Text(800, 49, TEXT("BLACKPINE"), 39, White, .5f);
        Text(800, 93, TEXT("STATION 09    /    RECOVERY"), 20, Amber, .5f);
        Text(1540, 70, FString::Printf(TEXT("%s   %02d / 04"),
            State.CrewCount() == 4 ? TEXT("SQUAD FULL") : TEXT("CREW"), State.CrewCount()), 23, Ice, 1);
        constexpr float Centres[] = { 351, 629, 997, 1307 };
        for (int32 I = 0; I < State.Seats.Num(); ++I)
        {
            const auto& Seat = State.Seats[I];
            const float X = Centres[I];
            const bool bMe = I == Mine;
            const bool bHot = (bMe || !Seat.IsOccupied()) &&
                Control(X - 110, 673, 220, 106, bMe ? EKeys::R : EKeys::F);
            Box(X - 110, 673, 220, 106, Black.CopyWithNewOpacity(.82f));
            if (bMe || bHot)
            {
                Box(X - 110, 673, 220, 3, bHot ? White : Amber);
            }
            const FString Label = Seat.IsOccupied() ? FString::Printf(TEXT("%s / %s"), Suits[I],
                DreyKit::Role(Seat.Loadout)) : FString(Suits[I]);
            Text(X, 695, Label, 26, bHot ? Amber : White, .5f, 205);
            Text(X, 727, Seat.IsOccupied() ? (bMe ? FString(TEXT("YOU")) : Seat.Name.Left(14)) :
                FString(TEXT("OPEN POD")), 18, White, .5f, 201);
            Text(X, 757, Seat.IsOccupied() ? ReadyLabel(Seat) : TEXT("+  INVITE FRIEND"), 19,
                Seat.IsOccupied() ? Ice : Amber, .5f, 205);
        }
        Link(56, 839, 189, EKeys::M, TEXT("[ M ]   MISSION"));
        Link(270, 839, 196, EKeys::L, TEXT("[ L ]   LOADOUT"));
        Link(490, 839, 191, EKeys::F, TEXT("[ F ]   FRIENDS"));
        Link(705, 839, 225, EKeys::Escape, TEXT("[ ESC ]   SETTINGS"));
        const auto& Me = State.Seats[Mine];
        Link(960, 839, 220, EKeys::R, Me.bReady ? TEXT("[ R ]   UNREADY") : TEXT("[ R ]   READY UP"));
        if (!Me.bReady)
        {
            Action(1207, 805, 335, EKeys::R, TEXT("READY UP"));
        }
        else if (Me.bHost && State.CanLaunch())
        {
            Action(1207, 805, 335, EKeys::Enter, TEXT("LAUNCH PODS"));
        }
        else
        {
            Action(1207, 805, 335, FKey(), Me.bHost ? TEXT("AWAITING CREW") : TEXT("AWAITING HOST"));
        }
        if (!State.LaunchError.IsEmpty())
        {
            Box(450, 592, 700, 58, Black);
            Text(800, 621, State.LaunchError, 24, Amber, .5f, 660);
        }
    }

    void FScreen::Loadout(EDreyLoadout Equipped, const APlayerController* PC)
    {
        for (int32 I = 0; I < int32(UE_ARRAY_COUNT(LoadoutKeys)); ++I)
        {
            const EDreyLoadout Kit = EDreyLoadout(I);
            const bool bEquipped = Kit == Equipped;
            const float X = 200 + 400 * I;
            const bool bHover = Control(X - 185, 60, 370, 720, LoadoutKeys[I]);
            Box(X - 155, 676, 310, 102, Black.CopyWithNewOpacity(.87f));
            if (bEquipped || bHover)
            {
                Box(X - 155, 676, 310, 4, bHover ? White : Amber);
            }
            FString Equipment = DreyKit::Weapon(Kit);
            if (Kit == EDreyLoadout::Medic)
            {
                Equipment += FString::Printf(TEXT(" + MEDKIT [ %s ]"), *UDreySettings::KeyLabel(PC, EDreyBind::Medkit));
            }
            Text(X, 699, DreyKit::Role(Kit), 24, White, .5f);
            Text(X, 727, Equipment, 18, White, .5f, 290);
            Text(X, 756, bEquipped ? FString(TEXT("EQUIPPED")) : FString::Printf(TEXT("[ %d ]   SELECT"), I + 1),
                19, bEquipped ? Ice : Amber, .5f, 290);
        }
        Text(55, 840, TEXT("LOADOUT    /    Roles can repeat. All crew can complete every objective."), 23);
        Link(1340, 840, 210, EKeys::Escape, TEXT("[ ESC ]   BACK"));
    }

    void FScreen::Overlay(EPanel Panel, bool bListen, const UDreySteam& Steam, bool bFull)
    {
        Controls.Reset();
        Box(0, 0, 1600, 900, Black.CopyWithNewOpacity(.65f));
        Box(383, 227, 834, 446, Black.CopyWithNewOpacity(.96f));
        Box(383, 227, 6, 446, Amber);
        if (Panel == EPanel::Brief)
        {
            Text(438, 287, TEXT("01    /    MISSION BRIEF"), 22, Amber);
            Text(438, 353, TEXT("BLACKPINE"), 50);
            Text(438, 429, TEXT("01    Take the ridge or creek to Spillway Mill."), 24);
            Text(438, 477, TEXT("02    Link both relays. Hold until the bridge lowers."), 24);
            Text(438, 525, TEXT("03    Bring the archive core to Freight Pad and hold."), 24);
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
            ForceVolatile(true);
        }

        virtual bool SupportsKeyboardFocus() const override { return true; }
        virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(Board); }

        virtual int32 OnPaint(const FPaintArgs&, const FGeometry& View, const FSlateRect&,
            FSlateWindowElementList& Out, int32 LayerId, const FWidgetStyle&, bool) const override
        {
            Controls.Reset();
            FSlateDrawElement::MakeBox(Out, LayerId, View.ToPaintGeometry(),
                FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, Black);
            const auto* PC = Owner.Get();
            const auto* State = PC ? PC->GetWorld()->GetGameState<AOrbitalGameState>() : nullptr;
            if (!State || !State->Seats.IsValidIndex(PC->SeatIndex))
            {
                return LayerId;
            }

            const FGeometry Geo = Frame(View);
            FScreen Screen{ Out, Geo, LayerId, Controls, Geo.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos()) };
            if (State->Phase == EOrbitalPhase::Descent)
            {
                Screen.Backdrop(Brushes[Descent]);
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
                Screen.Backdrop(Brushes[Crew]);
                Screen.Loadout(State->Seats[PC->SeatIndex].Loadout, PC);
                return Screen.Layer;
            }

            const bool bChart = State->Phase == EOrbitalPhase::Chart;
            const bool bListen = PC->GetNetMode() != NM_Standalone;
            const auto* Steam = PC->GetGameInstance()->GetSubsystem<UDreySteam>();
            const bool bOnline = Steam->Online();
            Screen.Backdrop(Brushes[bChart ? Bridge : Bay]);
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
        TWeakObjectPtr<AOrbitalController> Owner;
        TArray<FSlateBrush> Brushes;
        mutable TArray<FControl> Controls;
        EPanel Panel = EPanel::None;
    };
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
        Lobby.Reset();
    }
    Super::EndPlay(Reason);
}
