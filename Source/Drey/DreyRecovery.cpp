#include "DreyCharacter.h"

#include "DreyGameState.h"
#include "Orbital/DreyCrewComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "TimerManager.h"

namespace
{
    constexpr double ReviveDuration = 3.;
    constexpr double CameraCut = 1.1;
}

void ADreyCharacter::SetDowned(bool bDown)
{
    const FVector Carry = GetVelocity().GetClampedToMaxSize(400.);
    if (bDown)
    {
        ResetFire();
        StopSprint();
        StopJumping();
        ReleaseFocus();
        if (HasAuthority()) CancelRevive();
        GetCharacterMovement()->DisableMovement();
    }
    else
    {
        GetCharacterMovement()->SetMovementMode(MOVE_Walking);
        if (auto* PC = Cast<APlayerController>(Controller)) PC->SetViewTarget(this);
    }

    // Keep an authoritative, stationary interaction point. Chaos runs only on the viewing machines.
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, bDown ? ECR_Ignore : ECR_Block);
    if (GetNetMode() == NM_DedicatedServer || !GetMesh()->GetSkeletalMeshAsset()) return;
    auto* Body = GetMesh();
    Crew->SetComponentTickEnabled(!bDown);
    if (bDown)
    {
        // The four fitted suits share Manny's skeleton but were imported without physics assets.
        if (!Body->GetPhysicsAsset())
            Body->SetPhysicsAsset(LoadObject<UPhysicsAsset>(nullptr,
                TEXT("/Game/RetroFuturisticSoldier/Meshes/SKM_Soldier_Manny_Physics.SKM_Soldier_Manny_Physics")));
        Body->SetCollisionObjectType(ECC_PhysicsBody);
        Body->SetCollisionResponseToAllChannels(ECR_Ignore);
        Body->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
        Body->SetCollisionResponseToChannel(ECC_WorldDynamic, ECR_Block);
        Body->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
        Body->SetSimulatePhysics(true);
        Body->SetAllPhysicsLinearVelocity(Carry * .36 - GetActorForwardVector() * 70.);
        Body->SetAllPhysicsAngularVelocityInRadians(-GetActorRightVector() * 2.4);
        Body->WakeAllRigidBodies();
        UE_LOG(LogTemp, Display, TEXT("Drey down %s ragdoll=%d"), *GetName(), Body->IsSimulatingPhysics());
    }
    else
    {
        Body->SetSimulatePhysics(false);
        Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Body->AttachToComponent(GetCapsuleComponent(), FAttachmentTransformRules::KeepWorldTransform);
        Body->SetRelativeLocationAndRotation(GetBaseTranslationOffset(), GetBaseRotationOffset(),
            false, nullptr, ETeleportType::TeleportPhysics);
    }
}

void ADreyCharacter::StandUp(int32 RestoredHealth)
{
    Health = RestoredHealth;
    GetWorldTimerManager().ClearTimer(RespawnTimer);
    const double Now = GetWorld()->GetTimeSeconds();
    ProtectedUntil = Now + 3.;
    NextRegen = Now + 10.;
    OnRep_Health(0);
    ForceNetUpdate();
    UE_LOG(LogTemp, Display, TEXT("Drey recovered %s HP=%d at %.2f"), *GetName(), Health, Now);
}

bool ADreyCharacter::CanRevive(const ADreyCharacter* Other) const
{
    if (!IsValid(Other) || Other == this || Other->IsAlive() || !Other->GetPlayerState() ||
        FVector::DistSquared(GetActorLocation(), Other->GetActorLocation()) > FMath::Square(250.))
        return false;

    FCollisionQueryParams Sight(SCENE_QUERY_STAT(ReviveSight), false, this);
    Sight.AddIgnoredActor(Other);
    return !GetWorld()->LineTraceTestByChannel(GetActorLocation(), Other->GetActorLocation(), ECC_Visibility, Sight);
}

ADreyCharacter* ADreyCharacter::ReviveCandidate() const
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished() || !IsAlive() || GetWorld()->GetTimeSeconds() < RollEnds) return nullptr;
    ADreyCharacter* Nearest = nullptr;
    for (APlayerState* State : Game->PlayerArray)
    {
        auto* Other = State->GetPawn<ADreyCharacter>();
        if (CanRevive(Other) && (!Nearest || GetSquaredDistanceTo(Other) < GetSquaredDistanceTo(Nearest)))
            Nearest = Other;
    }
    return Nearest;
}

void ADreyCharacter::InteractPressed()
{
    if (IsAlive()) ServerInteract(true);
}

void ADreyCharacter::InteractReleased()
{
    ServerInteract(false);
}

void ADreyCharacter::ServerInteract_Implementation(bool bPressed)
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished() || !Controller || !IsAlive()) return;
    if (!bPressed)
    {
        // A tap can still board, dock or retrieve the core next to a downed teammate.
        if (ReviveEnds <= 0) return;
        const double Remaining = ReviveEnds - Game->GetServerWorldTimeSeconds();
        if (Remaining <= 0)
        {
            UpdateRecovery();
            return;
        }
        CancelRevive();
        if (Remaining > ReviveDuration - .35) Game->Interact(this);
        return;
    }
    if (ReviveEnds > 0) return;
    ReviveTarget = ReviveCandidate();
    if (ReviveTarget)
    {
        ReviveEnds = Game->GetServerWorldTimeSeconds() + ReviveDuration;
        ForceNetUpdate();
    }
    else Game->Interact(this);
}

void ADreyCharacter::CancelRevive()
{
    if (ReviveEnds <= 0) return;
    ReviveTarget = nullptr;
    ReviveEnds = 0;
    ForceNetUpdate();
}

float ADreyCharacter::ReviveProgress() const
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    return Game && ReviveTarget ? FMath::Clamp(1. - (ReviveEnds - Game->GetServerWorldTimeSeconds()) / ReviveDuration, 0., 1.) : 0.f;
}

void ADreyCharacter::UpdateRecovery()
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished() || !Controller) return;
    const double Now = Game->GetServerWorldTimeSeconds();
    if (!IsAlive())
    {
        if (Now - LastHurt >= CameraCut && !GetWorldTimerManager().IsTimerActive(RespawnTimer))
        {
            auto* PC = Cast<APlayerController>(Controller);
            const auto* Watching = PC ? Cast<ADreyCharacter>(PC->GetViewTarget()) : nullptr;
            if (!Watching || !Watching->IsAlive() || !Watching->GetController()) CycleCamera(true);
        }
        return;
    }
    if (Health < 100 && Now >= NextRegen)
    {
        const int32 Points = 1 + FMath::FloorToInt32((Now - NextRegen) * 5.);
        Health = FMath::Min(100, Health + Points);
        NextRegen += Points / 5.;
    }
    if (ReviveEnds <= 0) return;
    if (!CanRevive(ReviveTarget) || !ReviveTarget->Controller)
    {
        CancelRevive();
        return;
    }
    if (Now >= ReviveEnds)
    {
        ReviveTarget->StandUp(25);
        CancelRevive();
    }
}

void ADreyCharacter::ServerCycleCamera_Implementation(bool bNext)
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (Game && !Game->Finished() && !IsAlive() && GetWorld()->GetTimeSeconds() - LastHurt >= CameraCut)
        CycleCamera(bNext);
}

void ADreyCharacter::CycleCamera(bool bNext)
{
    auto* PC = Cast<APlayerController>(Controller);
    if (!PC) return;
    const auto& Players = GetWorld()->GetGameState()->PlayerArray;
    const auto* Watching = Cast<ADreyCharacter>(PC->GetViewTarget());
    const int32 Start = Watching ? FMath::Max(0, Players.IndexOfByKey(Watching->GetPlayerState())) : 0;
    const int32 Count = Players.Num();
    for (int32 Step = 1; Step <= Count; ++Step)
    {
        const int32 Index = (Start + Count + (bNext ? Step : -Step)) % Count;
        auto* Target = Players[Index]->GetPawn<ADreyCharacter>();
        if (Target && Target->Controller && Target->IsAlive())
        {
            PC->SetViewTarget(Target);
            UE_LOG(LogTemp, Display, TEXT("Drey %s spectating %s"), *GetName(), *Target->GetName());
            return;
        }
    }
}
