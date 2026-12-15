#include "DreyCharacter.h"

#include "Audio/DreyAudio.h"
#include "DreyGameState.h"
#include "DreyHeavy.h"
#include "DreyNibbler.h"
#include "Orbital/DreyCrewComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/SpringArmComponent.h"

namespace
{
    UNiagaraComponent* Burst(UWorld* World, UNiagaraSystem* System, FVector At, FRotator Rotation, float Scale = 1.f)
    {
        if (!System) return nullptr;
        UE_LOG(LogTemp, Verbose, TEXT("Drey FX %s at %s"), *System->GetName(), *At.ToString());
        return UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, System, At, Rotation, FVector(Scale),
            true, false, ENCPoolMethod::AutoRelease);
    }

    constexpr double TrailSeconds = .075;

    struct FCreatureTarget
    {
        ACharacter* Actor;
        FVector Head;
        float HeadRadius;
        float BodyRadius;
        double Damage = 0;
        bool bCritical = false;
    };

    // Distance from the suit, independent of the third-person camera boom.
    double ScoutFalloff(double Cm)
    {
        if (Cm <= 600) return 1.;
        if (Cm <= 1200) return 1. - (Cm - 600) / 1200.;
        if (Cm <= 2000) return .5 - .3 * (Cm - 1200) / 800.;
        return FMath::Max(0., (2700. - Cm) / 3500.);
    }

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
    if (!HasAuthority() && Ammo() > 0 && GetWorld()->GetTimeSeconds() >= RollEnds &&
        (ReloadEndAt == 0 || GetLoadout() == EDreyLoadout::Scout))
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
    bScoutQueued = GetLoadout() == EDreyLoadout::Scout && (ReloadEndAt > 0 || !Ammo());
    const FVector Direction = Aim.GetSafeNormal();
    UpdateFire(!Direction.ContainsNaN() && FVector::DotProduct(GetControlRotation().Vector(), Direction) >= .96
        ? &Direction : nullptr);
}

float ADreyCharacter::ReloadProgress() const
{
    if (ReloadEndAt <= 0) return -1.f;
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game) return -1.f;
    return FMath::Clamp(1. - (ReloadEndAt - Game->GetServerWorldTimeSeconds()) /
        DreyKit::Magazine(GetLoadout()).ReloadSeconds, 0., 1.);
}

void ADreyCharacter::ServerReload_Implementation()
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Controller || !Game || Game->Finished() || !IsAlive() || ReloadEndAt > 0 ||
        !Spent || GetWorld()->GetTimeSeconds() < RollEnds) return;
    if (BurstLeft)
    {
        bReloadAfterBurst = true;
        return;
    }
    if (GetLoadout() == EDreyLoadout::Scout) bTriggerHeld = false;
    bScoutQueued = false;
    StartReload();
}

void ADreyCharacter::StartReload()
{
    const auto Kit = GetLoadout();
    const double Duration = DreyKit::Magazine(Kit).ReloadSeconds;
    ReloadEndAt = GetWorld()->GetTimeSeconds() + (bHeavyCheckpoint ? Duration * .5 : Duration);
    UE_LOG(LogTemp, Verbose, TEXT("Drey reload %s %s ammo=%d until=%.3f"),
        *GetName(), DreyKit::Role(Kit), Ammo(), ReloadEndAt);
    ShowReload(false);
    ForceNetUpdate();
}

void ADreyCharacter::ShowReload_Implementation(bool bComplete)
{
    if (GetNetMode() != NM_DedicatedServer)
        DreyAudio::PlayReload(GetWorld(), GetActorLocation(), GetLoadout(), bComplete);
}

void ADreyCharacter::CancelReload()
{
    if (ReloadEndAt <= 0) return;
    bHeavyCheckpoint = GetLoadout() == EDreyLoadout::Heavy && ReloadProgress() >= .5f;
    ReloadEndAt = 0;
    ForceNetUpdate();
}

void ADreyCharacter::ResetFire()
{
    bTriggerHeld = bScoutQueued = bHeavyCheckpoint = bReloadAfterBurst = false;
    BurstLeft = 0;
    ReloadEndAt = 0;
}

void ADreyCharacter::UpdateFire(const FVector* InitialAim)
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Controller || !Game || Game->Finished() || !IsAlive())
    {
        ResetFire();
        return;
    }
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now < RollEnds)
    {
        bReloadAfterBurst = false;
        BurstLeft = 0;
        return;
    }
    const bool bScout = GetLoadout() == EDreyLoadout::Scout;
    const bool bFire = bTriggerHeld || bScoutQueued || BurstLeft;
    if (ReloadEndAt > 0 && Now >= ReloadEndAt)
    {
        ReloadEndAt = 0;
        Spent = bScout ? Spent - 1 : 0;
        bHeavyCheckpoint = false;
        TriggerDownAt = Now;
        ShowReload(true);
        ForceNetUpdate();
        if (Spent && !bFire) StartReload();
    }
    if (!bFire) return;
    if (!Ammo())
    {
        if (!ReloadEndAt) StartReload();
        return;
    }
    if (ReloadEndAt > 0)
    {
        if (!bScout) return;
        CancelReload();
    }
    if (Now < NextShot) return;
    bHeavyCheckpoint = bScoutQueued = false;
    ++Spent;
    Fire(InitialAim ? *InitialAim : GetControlRotation().Vector());
    if (!Ammo() || (bReloadAfterBurst && !BurstLeft))
    {
        bReloadAfterBurst = false;
        BurstLeft = 0;
        StartReload();
    }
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
    const double Range = bFan ? 2700. + FVector::Distance(Start, Eye) : 8000.;
    TArray<FVector_NetQuantize> Ends;
    Ends.Reserve(Count);
    uint16 Impacts = 0, Hits = 0;
    bool bCritical = false, bAcid = false;
    TWeakObjectPtr<ACharacter> FirstHit;
    for (int32 I = 0; I < Count; ++I)
    {
        const FVector Direction = ScatterDirection(I, View);
        FVector End = Start + Direction * Range;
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
            const auto* Special = Cast<ADreyHeavy>(Best->Actor);
            const double Critical = Special && Special->Kind == EDreyHeavyKind::Matriarch ? 1.5 : 2.;
            double Damage = DreyKit::Magazine(Kit).Damage;
            if (bFan)
            {
                // The centre accounts for 40 points, the twelve outer rays share 90.
                const FVector Point = bHead ? Best->Head : Best->Actor->GetActorLocation();
                Damage *= (I == 0 ? 4. / 13. : .75 / 13.) * ScoutFalloff(FVector::Distance(Eye, Point));
                if (Damage <= 0) { Ends.Emplace(End); continue; }
            }
            Best->Damage += bHead ? Damage * Critical : Damage;
            Best->bCritical |= bHead;
            bCritical |= bHead;
            if (!Hits)
            {
                FirstHit = Best->Actor;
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
        if (Target.Damage <= 0) continue;
        const int32 Damage = FMath::Max(1, FMath::RoundToInt(Target.Damage));
        ++Victims;
        if (auto* Heavy = Cast<ADreyHeavy>(Target.Actor))
            Heavy->HitByPlayer(*this, Target.bCritical, Damage);
        else if (auto* Small = Cast<ADreyNibbler>(Target.Actor))
            Small->HitByPlayer(*this, Target.bCritical, Damage);
    }
    // Reuse the first wound position. Lethal hits already have a death call.
    EDreyPain Pain = EDreyPain::Silent;
    if (FirstHit.IsValid())
        Pain = FirstHit->IsA<ADreyHeavy>() ? EDreyPain::Heavy : EDreyPain::Nibbler;
    ShowShot(Ends, Impacts, Hits, bCritical, bAcid, Pain);
    UE_LOG(LogTemp, Verbose, TEXT("Drey fire %s %s t=%.3f rays=%d victims=%d critical=%d ammo=%d"),
        *GetName(), DreyKit::Role(Kit), Now, Count, Victims, bCritical, Ammo());
}


void ADreyCharacter::ShowShot_Implementation(const TArray<FVector_NetQuantize>& Ends, uint16 Impacts,
    uint16 Hits, bool bCritical, bool bAcid, EDreyPain Pain)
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

    const float Scale = bFan ? 1.15f : Kit == EDreyLoadout::Medic ? .8f : 1.f;
    if (Flashes.IsValidIndex(int32(Kit))) Crew->PlayFlash(Flashes[int32(Kit)], Scale);

    bool bWoundShown = false;
    int32 SurfaceCount = 0;
    for (int32 I = 0; I < Ends.Num(); ++I)
    {
        const FVector End = Ends[I];
        const uint16 Bit = 1u << I;
        const FVector Delta = End - Start;
        const FVector Dir = Delta.GetSafeNormal();
        // Only sample the centre and two outer rays of a Scout fan.
        if (Tracer && (I == 0 || I == 6 || I == 10) && Delta.SizeSquared() > FMath::Square(120.))
        {
            // The Epic ribbon follows its owner. Move only the local visual, never a gameplay actor.
            if (auto* Trail = UNiagaraFunctionLibrary::SpawnSystemAtLocation(GetWorld(), Tracer,
                Start, Dir.Rotation(), FVector::OneVector, true, false))
            {
                Trail->SetVariablePosition(TEXT("User.SpawnPosition"), Start);
                Trail->SetVariableBool(TEXT("User.Hit"), false);
                Trail->SetVariableFloat(TEXT("User.InitialSpeed"), float(Delta.Size() / TrailSeconds));
                Trail->SetVariableFloat(TEXT("User.TrailDuration"), .045f);
                Trail->Activate();
                Trails.Add({Trail, Start, End, Now});
            }
        }
        if (Hits & Bit)
        {
            if (!bWoundShown)
            {
                if (const auto* Game = GetWorld()->GetGameState<ADreyGameState>()) Game->ShowWound(End, bAcid);
                if (Pain != EDreyPain::Silent)
                    DreyAudio::PlayPain(GetWorld(), End, Pain == EDreyPain::Heavy);
                bWoundShown = true;
            }
        }
        else if ((Impacts & Bit) && SurfaceCount < 3)
        {
            ShowSurfaceImpact(End, Dir);
            ++SurfaceCount;
        }
    }
    UpdateFlash();
}

void ADreyCharacter::ShowSurfaceImpact(FVector End, FVector Direction)
{
    // Recover the local surface from the quantized endpoint without adding network traffic.
    FHitResult Hit;
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(DreyImpact), false, this);
    if (!GetWorld()->LineTraceSingleByChannel(Hit, End - Direction * 24, End + Direction * 24, ECC_Visibility, Query))
        return;

    const auto* Part = Cast<UStaticMeshComponent>(Hit.GetComponent());
    const FString Name = Part ? GetNameSafe(Part->GetStaticMesh()) : FString();
    // Blackpine uses hidden cylinders for spruce trunks and merged industrial shells.
    const bool bTree = Name.Contains(TEXT("Spruce")) || Name.Contains(TEXT("BlackFir")) ||
        (Name == TEXT("Cylinder") && Part->GetComponentScale().Z > 5.);
    const bool bSteel = Name.Contains(TEXT("Station09")) || Name.Contains(TEXT("SpillwayMill")) ||
        Name.Contains(TEXT("FreightPad")) || Name.Contains(TEXT("HollowAndTrails")) ||
        Name.Contains(TEXT("Metal")) || Name.Contains(TEXT("Steel")) || Name.Contains(TEXT("Pipe"));
    UNiagaraSystem* System = bTree ? WoodImpact.Get() : bSteel ? MetalImpact.Get() : StoneImpact.Get();
    const FVector Normal = Hit.ImpactNormal;
    if (auto* Effect = Burst(GetWorld(), System, Hit.ImpactPoint + Normal * 2, Normal.Rotation()))
    {
        Effect->SetVariableVec3(TEXT("User.Hit Normal"), Normal);
        Effect->SetVariableVec3(TEXT("User.Hit Direction"), Direction);
        Effect->SetVariableVec3(TEXT("User.Hit Velocity"), Direction * 1500);
        Effect->Activate();
    }
}

void ADreyCharacter::UpdateFlash()
{
    const double Now = GetWorld()->GetTimeSeconds();
    for (int32 I = Trails.Num() - 1; I >= 0; --I)
    {
        const auto& Trail = Trails[I];
        if (auto* Effect = Trail.Effect.Get())
        {
            const double Alpha = FMath::Min(1., (Now - Trail.Started) / TrailSeconds);
            Effect->SetWorldLocation(FMath::Lerp(Trail.Start, Trail.End, Alpha));
            if (Alpha < 1.) continue;
            Effect->SetVariableBool(TEXT("User.Hit"), true);
        }
        Trails.RemoveAtSwap(I);
    }
    const float HealAge = Now - LastHeal;
    const float Age = Now - FMath::Max(LastShot, LastPredictedShot);
    if (Age >= .105f && HealAge >= .65f)
    {
        if (FlashLight->IsVisible()) FlashLight->SetVisibility(false);
        return;
    }

    const auto Kit = GetLoadout();
    const bool bHeal = HealAge < .65f;
    const FLinearColor Tint = bHeal ? FLinearColor(.12f, 1.f, .46f) : FLinearColor(1.f, .49f, .19f);
    const float Power = Kit == EDreyLoadout::Scout ? 470.f : Kit == EDreyLoadout::Heavy ? 225.f : 155.f;
    FlashLight->SetWorldLocation(bHeal ? GetActorLocation() + FVector(0, 0, 85) : Crew->GetPulseOrigin());
    FlashLight->SetLightColor(Tint);
    FlashLight->SetIntensity(bHeal ? 340.f * (1.f - HealAge / .65f) : Power * FMath::Square(1.f - Age / .105f));
    FlashLight->SetVisibility(true);
}
