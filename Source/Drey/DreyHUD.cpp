#include "DreyHUD.h"
#include "DreyCharacter.h"
#include "DreySettings.h"
#include "DreyGameState.h"
#include "Orbital/DreyCrewComponent.h"
#include "Engine/Canvas.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

void ADreyHUD::DrawHUD()
{
    Super::DrawHUD();
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (Game && Game->Finished())
    {
        ShowFlightLog(*Game);
        return;
    }
    const auto* Player = Cast<ADreyCharacter>(PlayerOwner->GetPawn());
    if (!Player || !Canvas)
    {
        return;
    }

    const float X = Canvas->SizeX * 0.5f;
    const float Y = Canvas->SizeY * 0.5f;
    const double Now = GetWorld()->GetTimeSeconds();
    const FLinearColor Red(0.9f, 0.04f, 0.02f);
    const FLinearColor Gold(1.f, 0.62f, 0.15f);
    auto Label = [this](const FString& Text, float Left, float Top, const FLinearColor& Colour, float Size)
    {
        DrawText(Text, FLinearColor::Black, Left + 1, Top + 1, nullptr, Size);
        DrawText(Text, Colour, Left, Top, nullptr, Size);
    };
    if (Game)
    {
        const EDreyGoal Goal = Game->GoalFor(Player);
        const FVector Point = Game->LocationOf(Goal);
        const int32 Metres = FMath::RoundToInt(FVector::Dist(Point, Player->GetActorLocation()) / 100);
        FString Task;
        FString Prompt;
        switch (Goal)
        {
        case EDreyGoal::RelayA:
        case EDreyGoal::RelayB:
        {
            const double ServerTime = Game->GetServerWorldTimeSeconds();
            if (Game->Relays)
            {
                const int32 Left = FMath::Max(0, FMath::CeilToInt32(Game->RelayExpiresAt - ServerTime));
                Task = FString::Printf(TEXT("SPILLWAY MILL    /    Link relay %s    00:%02d"),
                    Goal == EDreyGoal::RelayA ? TEXT("A") : TEXT("B"), Left);
            }
            else if (Metres > 55)
            {
                Task = TEXT("POD HOLLOW    /    Reach Spillway Mill");
            }
            else
            {
                Task = FString::Printf(TEXT("SPILLWAY MILL    /    Link A + B within %ds"), Game->RelayWindow());
                if (Game->RelayExpiresAt > 0 && ServerTime < Game->RelayExpiresAt + 3)
                    Label(TEXT("Time expired    /    Both relays reset"), 32, 59, Gold, 1.12f);
            }
            Prompt = Goal == EDreyGoal::RelayA ? TEXT("Activate relay A") : TEXT("Activate relay B");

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
            Task = FString::Printf(TEXT("SPILLWAY MILL    /    Defend the mill    /    Bridge lowering    %02d:%02d"),
                Left / 60, Left % 60);
            break;
        }
        case EDreyGoal::Archive:
            Task = Game->bCoreTaken ? TEXT("RECOVERY    /    Retrieve dropped core") : TEXT("STATION 09    /    Recover archive core");
            if (!Game->bCoreTaken && Game->GetServerWorldTimeSeconds() < Game->BridgeStartedAt + Game->BridgeDuration + 5)
                Label(TEXT("Bridge down    /    Cross to Station 09"), 32, 59, Gold, 1.12f);
            Prompt = TEXT("Take core");
            break;
        case EDreyGoal::Beacon:
            if (Game->Carrier == Player)
            {
                Task = TEXT("FREIGHT PAD    /    Dock core at beacon");
                Prompt = TEXT("Dock core");
            }
            else
            {
                Task = TEXT("FREIGHT PAD    /    Escort the carrier");
            }
            break;
        case EDreyGoal::Shuttle:
        {
            const int32 Left = FMath::CeilToInt(Game->SecondsLeft());
            if (Left > 0)
            {
                Task = FString::Printf(TEXT("FREIGHT PAD    /    Hold for shuttle    %02d:%02d"), Left / 60, Left % 60);
            }
            else
            {
                Task = TEXT("FREIGHT PAD    /    Board shuttle");
                Prompt = TEXT("Extract squad");
            }
            break;
        }
        default:
            break;
        }
        if (Game->MatriarchBonus != EDreyBonus::Hidden)
        {
            const bool bDone = Game->MatriarchBonus == EDreyBonus::Complete;
            const TCHAR* Bonus = bDone ? TEXT("BONUS    /    Matriarch killed") :
                TEXT("BONUS    /    Kill the Matriarch");
            Label(Bonus, 32, 59, bDone ? FLinearColor(0.37f, 1, 0.62f) : Gold, 1.12f);
        }
        if (!Task.IsEmpty())
        {
            const bool bNear = Game->InReach(Player, Goal);
            if (!bNear && Goal != EDreyGoal::Bridge && (Goal != EDreyGoal::Shuttle || Game->SecondsLeft() <= 0))
            {
                if (!Game->Relays && Metres <= 55)
                    Task += Goal == EDreyGoal::RelayA ? TEXT("    /    A") : TEXT("    /    B");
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
    const float Flash = FMath::Max(0.0, 1.0 - 3.0 * (Now - Player->LastHurt));
    if (Flash > 0 || !Player->IsAlive())
    {
        DrawRect(FLinearColor(0.32f, 0, 0, Player->IsAlive() ? Flash * 0.33f : 0.6f), 0, 0, X * 2, Y * 2);
    }
    if (!Player->IsAlive())
    {
        DrawText(TEXT("Returning to checkpoint"), FLinearColor::White, X - 85, Y, nullptr, 1.2f);
        return;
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
            const auto* Suit = Patient->FindComponentByClass<UDreyCrewComponent>();
            const TCHAR* Callsigns[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
            const int32 Slot = Suit ? Suit->GetSuitIndex() : -1;
            const TCHAR* Name = Patient == Player ? TEXT("SELF") :
                uint32(Slot) < UE_ARRAY_COUNT(Callsigns) ? Callsigns[Slot] : TEXT("ALLY");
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
    const FString Counter = FString::Printf(TEXT("%02d / %02d"), Loaded, Capacity);
    float Width, Height;
    GetTextSize(Counter, Width, Height, nullptr, 1.55f);
    Label(Counter, Right - Width, 2 * Y - 72, bLow ? Gold : FLinearColor::White, 1.55f);
    if (Progress >= 0 || bLow)
    {
        const FString Hint = Progress >= 0 ? FString(TEXT("RELOADING")) :
            FString::Printf(TEXT("[%s] RELOAD"), *UDreySettings::KeyLabel(PlayerOwner, EDreyBind::Reload));
        GetTextSize(Hint, Width, Height, nullptr, 1.f);
        Label(Hint, Right - Width, 2 * Y - 94, Gold, 1.f);
    }
    DrawRect(FLinearColor(0, 0, 0, .65f), Right - 134, 2 * Y - 39, 135, 8);
    DrawRect(Progress >= 0 ? Gold : FLinearColor::White, Right - 133, 2 * Y - 38,
        133 * (Progress >= 0 ? Progress : float(Loaded) / Capacity), 6);

    const float Kick = FMath::Max(0., 1. - (Now - Player->LastShot) * 5.);
    if (Kit == EDreyLoadout::Scout || Kick > 0)
    {
        const float Gap = (Kit == EDreyLoadout::Scout ? 18.f : 5.f) + Kick * 9.f;
        for (float Angle : {0.f, 90.f, 180.f, 270.f})
        {
            const FVector2D D = FVector2D(1, 0).GetRotated(Angle);
            DrawLine(X + D.X * Gap, Y + D.Y * Gap, X + D.X * (Gap + 5), Y + D.Y * (Gap + 5), FLinearColor::White, 1.6f);
        }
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
