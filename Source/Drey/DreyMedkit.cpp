#include "DreyCharacter.h"

#include "Audio/DreyAudio.h"
#include "DreyGameState.h"
#include "Engine/World.h"
#include "EngineUtils.h"

double ADreyCharacter::MedkitRemaining() const
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    return Game ? FMath::Max(0., MedkitReadyAt - Game->GetServerWorldTimeSeconds()) : 0.;
}

ADreyCharacter* ADreyCharacter::HealTarget() const
{
    // A nearby ally gets priority. Looking towards a particular ally breaks up a group.
    ADreyCharacter* Best = nullptr;
    ADreyCharacter* Self = nullptr;
    double BestScore = -1;
    bool bSolo = true;
    const FVector Forward = GetBaseAimRotation().Vector();
    const FVector Here = GetActorLocation();
    for (TActorIterator<ADreyCharacter> It(GetWorld()); It; ++It)
    {
        ADreyCharacter* Other = *It;
        if (Other == this)
        {
            if (Health < 100 && IsAlive()) Self = Other;
            continue;
        }
        if (!Other->GetPlayerState()) continue;
        bSolo = false;
        if (!Other->IsAlive() || Other->Health == 100) continue;
        const FVector Delta = Other->GetActorLocation() - Here;
        const double Distance = Delta.Size();
        if (Distance > 1200) continue;
        const double Facing = FVector::DotProduct(Forward, Delta.GetSafeNormal());
        if (Distance > 300 && Facing < .65) continue;
        FCollisionQueryParams Sight(SCENE_QUERY_STAT(MedicSight), false, this);
        Sight.AddIgnoredActor(Other);
        if (GetWorld()->LineTraceTestByChannel(Here, Other->GetActorLocation(), ECC_Visibility, Sight)) continue;

        const double Score = Facing + .5 * (1. - Distance / 1200.) + .002 * (100 - Other->Health);
        if (Score > BestScore)
        {
            Best = Other;
            BestScore = Score;
        }
    }
    return bSolo ? Self : Best;
}

void ADreyCharacter::ServerMedkit_Implementation()
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished() || !Controller || !IsAlive() || GetLoadout() != EDreyLoadout::Medic ||
        GetWorld()->GetTimeSeconds() < RollEnds || MedkitRemaining() > 0.) return;

    if (ADreyCharacter* Patient = HealTarget())
    {
        const int32 Before = Patient->Health;
        Patient->Health = FMath::Min(100, Before + 60);
        Patient->OnRep_Health(Before);
        MedkitReadyAt = Game->GetServerWorldTimeSeconds() + 18.;
        Patient->ForceNetUpdate();
        ForceNetUpdate();
        Patient->ShowHeal();
        UE_LOG(LogTemp, Display, TEXT("Drey medkit %s healed %s %d -> %d, ready=%.2f"),
            *GetName(), *Patient->GetName(), Before, Patient->Health, MedkitReadyAt);
    }
}

void ADreyCharacter::ShowHeal_Implementation()
{
    if (GetNetMode() == NM_DedicatedServer) return;
    LastHeal = GetWorld()->GetTimeSeconds();
    DreyAudio::PlayHeal(GetWorld(), GetActorLocation());
}
