#include "DreyCharacter.h"

#include "Audio/DreyAudio.h"
#include "DreyGameState.h"
#include "DreyHeavy.h"
#include "DreyNibbler.h"
#include "Orbital/DreyCrewComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/SpringArmComponent.h"
#include "TimerManager.h"

namespace
{
    struct FCreatureTarget
    {
        ACharacter* Actor;
        FVector Head;
        float HeadRadius;
        float BodyRadius;
        int32 Contacts = 0;
        bool bCritical = false;
    };

    // A central pulse, then two staggered rings. Keep the centre aligned with the crosshair.
    FVector ScatterDirection(int32 Index, const FRotationMatrix& View)
    {
        const FVector Forward = View.GetUnitAxis(EAxis::X);
        if (!Index) return Forward;
        const bool Inner = Index <= 4;
        const double Angle = (Index - 1) * (Inner ? UE_HALF_PI : UE_PI / 4.) + (Inner ? 0. : UE_PI / 8.);
        const FVector Offset = View.GetUnitAxis(EAxis::Y) * FMath::Cos(Angle) +
            View.GetUnitAxis(EAxis::Z) * FMath::Sin(Angle);
        return (Forward + Offset * (Inner ? .048 : .105)).GetSafeNormal();
    }
}

EDreyLoadout ADreyCharacter::GetLoadout() const
{
    return Crew->GetLoadout();
}

void ADreyCharacter::StartFire()
{
    if (!Controller || !IsAlive()) return;
    if (!HasAuthority() && GetWorld()->GetTimeSeconds() >= RollEnds)
    {
        // Give the owner immediate pose feedback while the host resolves the shot.
        LastPredictedShot = GetWorld()->GetTimeSeconds();
        Crew->PlayPulse();
    }
    ServerTrigger(true, GetControlRotation().Vector());
}

void ADreyCharacter::StopFire()
{
    if (HasAuthority() || IsLocallyControlled()) ServerTrigger(false, FVector::ZeroVector);
}

void ADreyCharacter::ServerTrigger_Implementation(bool bPressed, FVector_NetQuantizeNormal Aim)
{
    if (!bPressed)
    {
        bTriggerHeld = false;
        return;
    }
    if (!Controller || !IsAlive() || bTriggerHeld) return;
    const double Now = GetWorld()->GetTimeSeconds();
    bTriggerHeld = true;
    TriggerDownAt = Now;
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (Game && !Game->Finished() && Now >= NextShot && Now >= RollEnds && !Aim.ContainsNaN() &&
        FVector::DotProduct(GetControlRotation().Vector(), Aim.GetSafeNormal()) >= .96)
    {
        Fire(Aim.GetSafeNormal());
    }
}

void ADreyCharacter::UpdateFire()
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Controller || !Game || Game->Finished() || !IsAlive())
    {
        bTriggerHeld = false;
        BurstLeft = 0;
        return;
    }
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now < RollEnds)
    {
        BurstLeft = 0;
        return;
    }
    if (Now >= NextShot) Fire(GetControlRotation().Vector());
}

void ADreyCharacter::Fire(FVector Aim)
{
    const double Now = GetWorld()->GetTimeSeconds();
    const EDreyLoadout Kit = GetLoadout();
    double Delay = .20;
    switch (Kit)
    {
    case EDreyLoadout::Lead:
        if (!BurstLeft) BurstLeft = 3;
        Delay = --BurstLeft ? .09 : .28;
        break;
    case EDreyLoadout::Scout:
        Delay = .78;
        break;
    case EDreyLoadout::Heavy:
        Delay = FMath::Lerp(.145, .085, FMath::Clamp((Now - TriggerDownAt) / .65, 0., 1.));
        break;
    case EDreyLoadout::Medic:
        break;
    }
    // Absorb frame quantisation without dumping a backlog after a hitch.
    NextShot = FMath::Max(Now - .035, NextShot) + Delay;
    if (TriggerDownAt == Now) NextShot = Now + Delay;

    const FRotationMatrix View(Aim.Rotation());
    const FVector Eye = GetActorLocation() + Arm->TargetOffset;
    FVector Start = Eye + View.TransformVector(Arm->SocketOffset - FVector(Arm->TargetArmLength, 0, 0));
    FCollisionQueryParams Query(SCENE_QUERY_STAT(DreyFire), false, this);
    FHitResult Block;
    if (GetWorld()->SweepSingleByChannel(Block, Eye, Start, FQuat::Identity, ECC_Camera,
        FCollisionShape::MakeSphere(Arm->ProbeSize), Query))
    {
        Start = Block.Location;
    }

    // Snapshot the moving heads once. Resolve the entire fan before destroying any actor.
    TArray<FCreatureTarget, TInlineAllocator<56>> Targets;
    for (TActorIterator<ADreyNibbler> It(GetWorld()); It; ++It)
    {
        if (It->IsHostile())
            Targets.Add({*It, It->HeadLocation(), 15 * DreySize::MutantScale, 30 * DreySize::MutantScale});
    }
    for (TActorIterator<ADreyHeavy> It(GetWorld()); It; ++It)
    {
        const float Radius = It->GetCapsuleComponent()->GetScaledCapsuleRadius();
        Targets.Add({*It, It->HeadLocation(), FMath::Max(18.f, Radius * .48f), Radius * 1.2f});
    }

    const bool bFan = Kit == EDreyLoadout::Scout;
    const int32 Count = bFan ? 13 : 1;
    TArray<FVector_NetQuantize> Ends;
    Ends.Reserve(Count);
    uint16 Impacts = 0, Hits = 0;
    bool bCritical = false, bAcid = false;
    for (int32 I = 0; I < Count; ++I)
    {
        const FVector Direction = ScatterDirection(I, View);
        FVector End = Start + Direction * (bFan ? 2700. : 8000.);
        const uint16 Bit = 1u << I;
        if (GetWorld()->LineTraceSingleByChannel(Block, Start, End, ECC_Visibility, Query))
        {
            End = Block.ImpactPoint;
            Impacts |= Bit;
        }
        double Nearest = FVector::Distance(Start, End);
        FCreatureTarget* Best = nullptr;
        bool bHead = false;
        for (auto& Target : Targets)
        {
            const bool bHeadNear = FMath::PointDistToSegmentSquared(Target.Head, Start, End) <= FMath::Square(Target.HeadRadius);
            const FVector Point = bHeadNear ? Target.Head : Target.Actor->GetActorLocation();
            const double Along = FVector::DotProduct(Point - Start, Direction);
            if (Along <= 0 || Along >= Nearest) continue;
            const double OffsetSq = FVector::DistSquared(Point, Start + Along * Direction);
            if (!bHeadNear && OffsetSq > FMath::Square(Target.BodyRadius)) continue;
            if (GetWorld()->LineTraceTestByChannel(Eye, Point, ECC_Visibility, Query)) continue;
            Best = &Target;
            Nearest = Along;
            bHead = bHeadNear;
        }
        if (Best)
        {
            // Reward a centred Scout blast without making the outer spread equally strong.
            Best->Contacts += bFan && I == 0 ? 3 : 1;
            Best->bCritical |= bHead;
            bCritical |= bHead;
            if (!Hits)
            {
                const auto* Special = Cast<ADreyHeavy>(Best->Actor);
                bAcid = Special && Special->Kind == EDreyHeavyKind::Gallnut;
            }
            Hits |= Bit;
            End = Start + Nearest * Direction;
        }
        Ends.Emplace(End);
    }

    int32 Victims = 0;
    for (const auto& Target : Targets)
    {
        if (!Target.Contacts) continue;
        ++Victims;
        if (auto* Heavy = Cast<ADreyHeavy>(Target.Actor))
            Heavy->HitByPlayer(*this, Target.bCritical, FMath::Min(8, Target.Contacts));
        else if (auto* Small = Cast<ADreyNibbler>(Target.Actor))
            Small->HitByPlayer(*this, Target.bCritical, bFan ? 2 : 1);
    }
    ShowShot(Ends, Impacts, Hits, bCritical, bAcid);
    UE_LOG(LogTemp, Verbose, TEXT("Drey fire %s %s t=%.3f rays=%d victims=%d critical=%d"),
        *GetName(), DreyKit::Role(Kit), Now, Count, Victims, bCritical);
}


void ADreyCharacter::ShowShot_Implementation(const TArray<FVector_NetQuantize>& Ends, uint16 Impacts,
    uint16 Hits, bool bCritical, bool bAcid)
{
    if (GetNetMode() == NM_DedicatedServer || Ends.IsEmpty()) return;
    const double Now = GetWorld()->GetTimeSeconds();
    const auto Kit = GetLoadout();
    const bool bLocal = IsLocallyControlled();
    const bool bFan = Kit == EDreyLoadout::Scout;
    LastShot = Now;
    if (Now - LastPredictedShot > .08) Crew->PlayPulse();
    LastPredictedShot = -1;
    const FVector Start = Crew->GetPulseOrigin();
    DreyAudio::PlayShot(GetWorld(), Start, Kit, bLocal && Hits != 0, bLocal && bCritical);
    if (Hits)
    {
        LastHit = Now;
        bCriticalHit = bCritical;
    }

    const FVector Colour = Kit == EDreyLoadout::Medic ? FVector(1.8, 14., 11.) :
        Kit == EDreyLoadout::Lead ? FVector(10., 14., 18.) : FVector(22., bFan ? 5. : 10., 1.1);
    Streaks->SetVectorParameterValueOnMaterials(TEXT("Color"), Colour);
    Streaks->ClearInstances();
    TArray<FTransform> Lines;
    Lines.Reserve(Ends.Num() * 4);
    auto Segment = [&Lines](FVector From, FVector To, float Width)
    {
        const FVector Line = To - From;
        if (Line.SizeSquared() > 1.)
            Lines.Emplace(Line.Rotation().Quaternion(), (From + To) * .5, FVector(Line.Size(), Width, Width) / 100.);
    };

    bool bWoundShown = false;
    for (int32 I = 0; I < Ends.Num(); ++I)
    {
        const FVector End = Ends[I];
        const uint16 Bit = 1u << I;
        const FVector Delta = End - Start;
        const FVector Dir = Delta.GetSafeNormal();
        const double Distance = Delta.Size();
        // Short, broken streaks leave the reticle clear and give bright surfaces a brief spark.
        const double Near = FMath::Min(320., Distance * .74);
        Segment(Start, Start + Dir * Near, bFan ? .66f : 1.2f);
        if (Distance > 675)
        {
            const double At = Distance * FMath::FRandRange(.46f, .88f);
            Segment(Start + Dir * At, Start + Dir * (At + 66), .96f);
        }
        if (Hits & Bit)
        {
            if (!bWoundShown)
            {
                if (const auto* Game = GetWorld()->GetGameState<ADreyGameState>()) Game->ShowWound(End, bAcid);
                bWoundShown = true;
            }
        }
        else if (Impacts & Bit)
        {
            for (int32 J = 0; J < (bFan ? 2 : 5); ++J)
                Segment(End, End + (FMath::VRand() - Dir * .75) * FMath::FRandRange(6.f, 32.f), .85f);
        }
    }
    Streaks->AddInstances(Lines, false, true, false);
    GetWorldTimerManager().SetTimer(FlashTimer, FTimerDelegate::CreateWeakLambda(this, [this]()
    {
        Streaks->ClearInstances();
    }), bFan ? .085f : .056f, false);
    UpdateFlash();
}

void ADreyCharacter::UpdateFlash()
{
    const double Now = GetWorld()->GetTimeSeconds();
    const float HealAge = Now - LastHeal;
    const float Age = Now - FMath::Max(LastShot, LastPredictedShot);
    if (Age >= .105f && HealAge >= .65f)
    {
        if (FlashLight->IsVisible()) FlashLight->SetVisibility(false);
        return;
    }

    const auto Kit = GetLoadout();
    const bool bHeal = HealAge < .65f;
    const FLinearColor Tint = bHeal ? FLinearColor(.12f, 1.f, .46f) :
        Kit == EDreyLoadout::Medic ? FLinearColor(.22f, 1.f, .93f) :
        Kit == EDreyLoadout::Lead ? FLinearColor(.65f, .85f, 1.f) : FLinearColor(1.f, .38f, .085f);
    const float Power = Kit == EDreyLoadout::Scout ? 1750.f : Kit == EDreyLoadout::Heavy ? 750.f : 460.f;
    FlashLight->SetWorldLocation(bHeal ? GetActorLocation() + FVector(0, 0, 85) : Crew->GetPulseOrigin());
    FlashLight->SetLightColor(Tint);
    FlashLight->SetIntensity(bHeal ? 340.f * (1.f - HealAge / .65f) : Power * FMath::Square(1.f - Age / .105f));
    FlashLight->SetVisibility(true);
}
