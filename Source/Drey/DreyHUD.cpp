#include "DreyHUD.h"
#include "DreyCharacter.h"
#include "DreyHeavy.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerState.h"
#include "DreySettings.h"
#include "DreyGameState.h"
#include "Orbital/DreyCrewComponent.h"
#include "Engine/Canvas.h"
#include "CanvasItem.h"
#include "GlobalRenderResources.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

namespace
{
    const TCHAR* Callsign(const ADreyCharacter* Player)
    {
        const auto* Suit = Player->FindComponentByClass<UDreyCrewComponent>();
        const TCHAR* Names[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
        const int32 Slot = Suit ? Suit->GetSuitIndex() : -1;
        return uint32(Slot) < UE_ARRAY_COUNT(Names) ? Names[Slot] : TEXT("ALLY");
    }

    void Triangle(TArray<FCanvasUVTri>& Tris, FVector2D A, FVector2D B, FVector2D C, FLinearColor Colour)
    {
        auto& Tri = Tris.AddDefaulted_GetRef();
        Tri.V0_Pos = A;
        Tri.V1_Pos = B;
        Tri.V2_Pos = C;
        Tri.V0_Color = Tri.V1_Color = Tri.V2_Color = Colour;
    }

    void FadeVision(UCanvas& Canvas, FVector2D Centre, double Open)
    {
        // Interpolate opacity across a broad moving falloff. Let it pass through
        // the centre so the last patch of vision dims instead of snapping shut.
        constexpr int32 Sectors = 64;
        constexpr int32 Rings = 20;
        constexpr double Feather = .72;
        const double Start = (1. + Feather) * Open - Feather;
        const double Radius = Centre.Size() * 1.01;
        const double Dim = .5 * FMath::Square(1. - Open);
        FCanvasTriangleItem Fade(FCanvasUVTri(), GWhiteTexture);
        Fade.BlendMode = SE_BLEND_Translucent;
        auto& Tris = Fade.TriangleList;
        Tris.Reset(2 * Rings * Sectors);
        FVector2D Dirs[Sectors + 1];
        for (int32 I = 0; I <= Sectors; ++I)
            Dirs[I] = FVector2D(Radius, 0).GetRotated(360. * I / Sectors);

        auto Shade = [&](double R)
        {
            const double Alpha = FMath::Lerp(Dim, 1., FMath::SmoothStep(Start, Start + Feather, R));
            return FLinearColor(0, 0, 0, Alpha);
        };
        for (int32 Ring = 0; Ring < Rings; ++Ring)
        {
            const double Inner = double(Ring) / Rings;
            const double Outer = double(Ring + 1) / Rings;
            const FLinearColor From = Shade(Inner), To = Shade(Outer);
            for (int32 I = 0; I < Sectors; ++I)
            {
                const FVector2D A = Dirs[I], B = Dirs[I + 1];
                Triangle(Tris, Centre + A * Inner, Centre + B * Inner, Centre + A * Outer, From);
                Tris.Last().V2_Color = To;
                Triangle(Tris, Centre + B * Inner, Centre + B * Outer, Centre + A * Outer, To);
                Tris.Last().V0_Color = From;
            }
        }
        Canvas.DrawItem(Fade);
    }

    void MagazineIcons(UCanvas& Canvas, EDreyLoadout Kit, int32 Loaded, float Right, float Bottom)
    {
        // Pixel coordinates from the central axis. Each profile has its own nose, shoulder and rim.
        struct FShape { int32 Half, Tip, Neck, Height, Pitch; };
        static constexpr FShape Shapes[] = {
            {3, 0, 6, 19, 9}, {5, 4, 2, 20, 14}, {3, 1, 4, 14, 9}, {3, 1, 3, 15, 9}
        };
        const auto [Half, Tip, Neck, Height, Pitch] = Shapes[int32(Kit)];
        const int32 Count = DreyKit::Magazine(Kit).Capacity;
        TArray<FCanvasUVTri> Tris;
        Tris.Reserve(Count * 16);
        for (int32 I = 0; I < Count; ++I)
        {
            const double X = Right - Half - I % 30 * Pitch;
            const double Y = Bottom - Height - I / 30 * (Height + 3);
            auto Band = [&](double Top, double Base, double W1, double W2, FLinearColor Colour)
            {
                Triangle(Tris, {X-W1,Y+Top}, {X+W1,Y+Top}, {X-W2,Y+Base}, Colour);
                Triangle(Tris, {X+W1,Y+Top}, {X+W2,Y+Base}, {X-W2,Y+Base}, Colour);
            };
            const auto White = FLinearColor::White;
            const auto Black = FLinearColor::Black;
            Band(-1, Neck, Tip+1, Half+1, Black);
            Band(Neck, Height+1, Half+1, Half+1, Black);
            Band(0, Neck, Tip, Half, White);
            Band(Neck, Height-3, Half, Half, White);
            Band(Height-2, Height, Half, Half, White);
            if (I >= Loaded)
            {
                Band(2, Neck+1, Tip, Half-1, Black);
                Band(Neck+1, Height-4, Half-1, Half-1, Black);
            }
        }
        Canvas.K2_DrawTriangle(nullptr, MoveTemp(Tris));
    }
}

void ADreyHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    const auto* Player = Cast<ADreyCharacter>(PlayerOwner->GetPawn());
    const double Now = GetWorld()->GetTimeSeconds();
    const double HurtAge = Player ? Now - Player->LastHurt : 10.;
    if (Game && Game->Finished() && (!Player || Player->IsAlive() || HurtAge >= 1.1))
    {
        ShowFlightLog(*Game);
        return;
    }
    if (!Player || !Canvas)
    {
        return;
    }

    const float X = Canvas->SizeX * 0.5f;
    const float Y = Canvas->SizeY * 0.5f;
    const FLinearColor Red(0.9f, 0.04f, 0.02f);
    const FLinearColor Gold(1.f, 0.62f, 0.15f);
    auto Label = [this](const FString& Text, float Left, float Top, const FLinearColor& Colour, float Size)
    {
        DrawText(Text, FLinearColor::Black, Left + 1, Top + 1, nullptr, Size);
        DrawText(Text, Colour, Left, Top, nullptr, Size);
    };
    auto Centred = [&](const FString& Text, float Top, FLinearColor Colour)
    {
        float W, H;
        GetTextSize(Text, W, H, nullptr, 1.15f);
        Label(Text, X - W * .5f, Top, Colour, 1.15f);
    };
    if (HurtAge < .45)
    {
        const float Flash = 1.f - FMath::SmoothStep(.04f, .45f, float(HurtAge));
        DrawRect(FLinearColor(.95f, .005f, 0, Flash * .46f), 0, 0, X * 2, Y * 2);
    }
    if (!Player->IsAlive())
    {
        const auto* Watching = Cast<ADreyCharacter>(PlayerOwner->GetViewTarget());
        if (HurtAge < 1.05 || !Watching || !Watching->IsAlive())
        {
            if (HurtAge >= 1.05) DrawRect(FLinearColor::Black, 0, 0, X * 2, Y * 2);
            else if (HurtAge > .08) FadeVision(*Canvas, {X,Y}, 1. - FMath::SmoothStep(.08, 1.05, HurtAge));
            return;
        }
        Centred(FString::Printf(TEXT("SPECTATING    /    %s    %d HP"), Callsign(Watching), Watching->GetHealth()),
            2 * Y - 86, FLinearColor::White);
        Centred(FString::Printf(TEXT("[%s] Previous    [%s] Next"),
            *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Focus),
            *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Fire)), 2 * Y - 60, Gold);
        if (Game)
        {
            for (APlayerState* State : Game->PlayerArray)
            {
                const auto* Helper = State->GetPawn<ADreyCharacter>();
                if (Helper && Helper->Reviving() == Player)
                {
                    Centred(FString::Printf(TEXT("%s IS REVIVING YOU"), Callsign(Helper)), Y + 50, Gold);
                    DrawRect(Gold, X - 90, Y + 76, 180 * Helper->ReviveProgress(), 5);
                    break;
                }
            }
        }
    }
    if (Game && Game->MatriarchBonus == EDreyBonus::Active)
    {
        if (!Matriarch.IsValid())
        {
            for (TActorIterator<ADreyHeavy> It(GetWorld()); It; ++It)
                if (It->Kind == EDreyHeavyKind::Matriarch) { Matriarch = *It; break; }
        }
        if (Matriarch.IsValid())
        {
            const float Span = FMath::Min(480.f, X * .8f);
            const float Top = X < 760 ? 90 : 28;
            Centred(TEXT("MATRIARCH"), Top, FLinearColor::White);
            DrawRect(FLinearColor::Black, X - Span / 2 - 2, Top + 22, Span + 4, 12);
            DrawRect(FLinearColor(.14f,.02f,.02f), X - Span / 2, Top + 24, Span, 8);
            DrawRect(Red, X - Span / 2, Top + 24, Span * Matriarch->HealthFraction(), 8);
        }
    }
    if (!Player->IsAlive()) return;
    if (Game)
    {
        const auto* Down = Player->Reviving() ? Player->Reviving() : Player->ReviveCandidate();
        for (APlayerState* State : Game->PlayerArray)
        {
            const auto* Other = State->GetPawn<ADreyCharacter>();
            if (!Other || Other->IsAlive() || Other == Down) continue;
            FVector2D Screen;
            if (PlayerOwner->ProjectWorldLocationToScreen(Other->GetActorLocation(), Screen))
                Label(FString::Printf(TEXT("+  %s   %d m"), Callsign(Other),
                    FMath::RoundToInt(Player->GetDistanceTo(Other) / 100.f)), Screen.X - 30, Screen.Y - 18, Gold, 1.f);
        }
        if (Down)
        {
            const FString Help = Player->Reviving() ? FString::Printf(TEXT("REVIVING    %s"), Callsign(Down)) :
                FString::Printf(TEXT("Hold [%s] to revive %s"), *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Interact), Callsign(Down));
            Centred(Help, Y + 94, Gold);
            if (Player->Reviving())
            {
                DrawRect(FLinearColor::Black, X - 92, Y + 118, 184, 9);
                DrawRect(Gold, X - 90, Y + 120, 180 * Player->ReviveProgress(), 5);
            }
        }
        const EDreyGoal Goal = Game->GoalFor(Player);
        const FVector Point = Game->LocationOf(Goal);
        const int32 Metres = FMath::RoundToInt(FVector::Dist(Point, Player->GetActorLocation()) / 100);
        FString Task;
        FString Prompt;
        bool bShowDistance = false;
        switch (Goal)
        {
        case EDreyGoal::RelayA:
        case EDreyGoal::RelayB:
        {
            Prompt = Goal == EDreyGoal::RelayA ? TEXT("Activate relay A") : TEXT("Activate relay B");
            if (Game->Discovery < EDreyDiscovery::Controls && !Game->Relays)
            {
                Task = Game->Discovery == EDreyDiscovery::Bridge ?
                    TEXT("Lower the Spillway bridge") : TEXT("Reach Station 09");
                break;
            }

            const double ServerTime = Game->GetServerWorldTimeSeconds();
            bShowDistance = true;
            if (Game->Relays)
            {
                const int32 Left = FMath::Max(0, FMath::CeilToInt32(Game->RelayExpiresAt - ServerTime));
                Task = FString::Printf(TEXT("Activate the second relay    /    %s    00:%02d"),
                    Goal == EDreyGoal::RelayA ? TEXT("A") : TEXT("B"), Left);
            }
            else
            {
                Task = FString::Printf(TEXT("Restore power to the bridge    /    Link A + B within %ds"), Game->RelayWindow());
                if (Game->RelayExpiresAt > 0 && ServerTime < Game->RelayExpiresAt + 3)
                    Label(TEXT("Time expired    /    Both relays reset"), 32, 59, Gold, 1.12f);
            }

            // Show both possible starting points, then point to the remaining switch.
            if (Metres <= 55 || Game->Relays)
            {
                for (const auto Relay : {EDreyGoal::RelayA, EDreyGoal::RelayB})
                {
                    if (Game->Relays && Relay != Goal) continue;
                    const FVector Target = Game->LocationOf(Relay);
                    const FVector Delta = Target - Player->GetActorLocation();
                    // The large physical signs take over at close range.
                    if (Delta.SizeSquared() <= 1500 * 1500) continue;
                    const TCHAR* Letter = Relay == EDreyGoal::RelayA ? TEXT("A") : TEXT("B");
                    FVector2D Screen;
                    if (PlayerOwner->ProjectWorldLocationToScreen(Target + FVector(0, 0, 420), Screen) &&
                        Screen.X > 30 && Screen.X < X * 2 - 30 && Screen.Y > 90 && Screen.Y < Y * 2 - 90)
                    {
                        Label(Letter, Screen.X - 6, Screen.Y - 12, Gold, 1.5f);
                    }
                    else if (Game->Relays)
                    {
                        const bool bRight = FVector::DotProduct(Delta, FRotationMatrix(PlayerOwner->GetControlRotation()).GetUnitAxis(EAxis::Y)) > 0;
                        Label(bRight ? FString(Letter) + TEXT("  >") : FString(TEXT("<  ")) + Letter,
                            bRight ? X * 2 - 72 : 30, Y - 12, Gold, 1.5f);
                    }
                }
            }
            break;
        }
        case EDreyGoal::Bridge:
        {
            const int32 Left = FMath::CeilToInt32(Game->BridgeSecondsLeft());
            Task = FString::Printf(TEXT("Defend Spillway Mill    /    Bridge lowering    %02d:%02d"),
                Left / 60, Left % 60);
            break;
        }
        case EDreyGoal::Archive:
            if (Game->bCoreTaken)
                Task = TEXT("Retrieve the dropped core");
            else if (Game->Discovery >= EDreyDiscovery::Core)
                Task = TEXT("Recover the archive core");
            else if (Game->Discovery == EDreyDiscovery::Station)
                Task = TEXT("Locate the archive core");
            else
            {
                Task = TEXT("Reach Station 09");
                if (Game->GetServerWorldTimeSeconds() < Game->BridgeStartedAt + Game->BridgeDuration + 5)
                    Label(TEXT("Bridge down"), 32, 59, Gold, 1.12f);
            }
            bShowDistance = Game->bCoreTaken || Game->Discovery >= EDreyDiscovery::Core;
            Prompt = TEXT("Take core");
            break;
        case EDreyGoal::Beacon:
            bShowDistance = Game->DockedAt > 0 || Game->Discovery == EDreyDiscovery::Pad;
            if (Game->DockedAt > 0)
            {
                Task = TEXT("Retrieve the core from the beacon");
                Prompt = TEXT("Retrieve core");
            }
            else if (Game->Carrier == Player)
            {
                Task = bShowDistance ? TEXT("Activate the extraction beacon") : TEXT("Reach the extraction point");
                Prompt = TEXT("Dock core");
            }
            else
            {
                Task = bShowDistance ? TEXT("Escort the carrier to the beacon") : TEXT("Escort the carrier to extraction");
            }
            break;
        case EDreyGoal::Shuttle:
        {
            const int32 Left = FMath::CeilToInt(Game->SecondsLeft());
            bShowDistance = Left <= 0;
            if (Left > 0)
            {
                Task = FString::Printf(TEXT("Hold until extraction    %02d:%02d"), Left / 60, Left % 60);
            }
            else if (Game->Carrier == Player)
            {
                Task = TEXT("Board with the core");
                Prompt = TEXT("Extract squad");
            }
            else
            {
                Task = TEXT("Escort the carrier to the shuttle");
            }
            break;
        }
        default:
            break;
        }
        if (Game->MatriarchBonus != EDreyBonus::Hidden)
        {
            const bool bDone = Game->MatriarchBonus == EDreyBonus::Complete;
            const TCHAR* Bonus = bDone ? TEXT("BONUS    /    Matriarch repelled") :
                TEXT("BONUS    /    Repel the Matriarch");
            Label(Bonus, 32, 59, bDone ? FLinearColor(0.37f, 1, 0.62f) : Gold, 1.12f);
        }
        if (!Task.IsEmpty())
        {
            const bool bNear = Game->InReach(Player, Goal);
            if (!bNear && bShowDistance)
            {
                if (Goal == EDreyGoal::RelayA && !Game->Relays) Task += TEXT("    /    A");
                if (Goal == EDreyGoal::RelayB && !Game->Relays) Task += TEXT("    /    B");
                Task += FString::Printf(TEXT("    %d m"), Metres);
            }
            Label(Task, 32, 28, FLinearColor::White, 1.28f);
            if (bNear && !Prompt.IsEmpty())
            {
                Prompt = FString::Printf(TEXT("[%s]  %s"), *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Interact), *Prompt);
                float W = 0, H = 0;
                GetTextSize(Prompt, W, H, nullptr, 1.3f);
                DrawRect(FLinearColor(0, 0, 0, .8f), X - W * .5f - 10, Y + 49, W + 20, H + 10);
                Label(Prompt, X - W * .5f, Y + 54, Gold, 1.3f);
            }
        }
    }
    const EDreyLoadout Kit = Player->GetLoadout();
    const FLinearColor Mint(.25f, 1.f, .62f);
    const float Restore = FMath::Max(0., 1. - (Now - Player->LastHeal) * 1.4);
    if (Restore > 0)
        DrawRect(FLinearColor(.02f, .56f, .25f, Restore * .23f), 0, 0, X * 2, Y * 2);
    Label(FString::Printf(TEXT("%s   /   %s"), DreyKit::Role(Kit), DreyKit::Weapon(Kit)),
        32, 2 * Y - 68, FLinearColor::White, 1.03f);
    if (Kit == EDreyLoadout::Medic)
    {
        const double Remaining = Player->MedkitRemaining();
        FString Prompt = FString::Printf(TEXT("[%s]  MEDKIT"), *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Medkit));
        const auto* Patient = Remaining <= 0 ? Player->HealTarget() : nullptr;
        if (Remaining > 0)
        {
            Prompt += FString::Printf(TEXT("   %ds"), FMath::CeilToInt32(Remaining));
        }
        else if (Patient)
        {
            const TCHAR* Name = Patient == Player ? TEXT("SELF") : Callsign(Patient);
            Prompt += FString::Printf(TEXT("   /   %s   %d HP"), Name, Patient->GetHealth());
        }
        else
        {
            Prompt += TEXT("   /   READY");
        }
        Label(Prompt, 32, 2 * Y - 92, Patient ? Mint : FLinearColor::White, 1.04f);
    }

    const int32 Loaded = Player->Ammo();
    const int32 Capacity = DreyKit::Magazine(Kit).Capacity;
    const float Progress = Player->ReloadProgress();
    const bool bLow = Loaded <= Capacity / 4;
    const float Right = 2 * X - 32;
    const float CounterY = 2 * Y - (Kit == EDreyLoadout::Heavy ? 113 : 83);
    const FString Counter = FString::Printf(TEXT("%02d / %02d"), Loaded, Capacity);
    float Width, Height;
    GetTextSize(Counter, Width, Height, nullptr, 1.55f);
    Label(Counter, Right - Width, CounterY, bLow ? Gold : FLinearColor::White, 1.55f);
    if (Progress >= 0 || bLow)
    {
        const FString Hint = Progress >= 0 ? FString(TEXT("RELOADING")) :
            FString::Printf(TEXT("[%s] RELOAD"), *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Reload));
        GetTextSize(Hint, Width, Height, nullptr, 1.f);
        Label(Hint, Right - Width, CounterY - 22, Gold, 1.f);
    }
    MagazineIcons(*Canvas, Kit, Loaded, Right, 2 * Y - 30);
    if (Progress >= 0)
    {
        DrawRect(FLinearColor::Black, X - 32, Y + 36, 64, 7);
        DrawRect(Gold, X - 31, Y + 37, 62 * Progress, 5);
    }

    // Show relative accuracy at both zoom levels. Leave the centre dot and hit markers fixed.
    const float Gap = (Kit == EDreyLoadout::Scout ? 17.f : 4.f) + Player->SpreadDegrees() * 7.f;
    const float Pulse = FMath::Max(0., 1. - (Now - Player->LastShot) * 5.);
    for (float Angle : {0.f, 90.f, 180.f, 270.f})
    {
        const FVector2D D = FVector2D(1, 0).GetRotated(Angle);
        const float Tip = Gap + 5.f + Pulse * 3.f;
        DrawLine(X + D.X * Gap, Y + D.Y * Gap, X + D.X * Tip, Y + D.Y * Tip, FLinearColor::White, 1.6f);
    }
    const bool bHit = Now - Player->LastHit < 0.14;
    DrawRect(FLinearColor::Black, X - 2, Y - 2, 5, 5);
    DrawRect(FLinearColor::White, X - 1, Y - 1, 3, 3);
    if (bHit)
    {
        for (int DX : {-1, 1})
        {
            for (int DY : {-1, 1})
            {
                const float Tip = Player->bCriticalHit ? 15.f : 10.f;
                DrawLine(X + DX * 5, Y + DY * 5, X + DX * Tip, Y + DY * Tip, Player->bCriticalHit ? Gold : Red, 2);
            }
        }
    }

    const int32 Health = Player->GetHealth();
    const FLinearColor FillColour = Restore > 0 ? Mint : Health <= 40 ? Red : FLinearColor::White;
    const FLinearColor Outline(.65f, .65f, .65f);
    for (int32 I = 0; I < 5; ++I)
    {
        const float Left = 32 + 27 * I;
        const float Fill = FMath::Clamp((Health - 20 * I) / 20.f, 0.f, 1.f);
        DrawRect(Outline, Left - 1, 2 * Y - 39, 26, 8);
        DrawRect(FLinearColor::Black, Left, 2 * Y - 38, 24, 6);
        if (Fill > 0)
            DrawRect(FillColour, Left, 2 * Y - 38, 24 * Fill, 6);
    }
}
