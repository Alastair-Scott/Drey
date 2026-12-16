#include "DreyNibbler.h"
#include "DreyPlayerState.h"

#include "AIController.h"
#include "Navigation/PathFollowingComponent.h"
#include "Audio/DreyAudio.h"
#include "Brood/NibblerVisualComponent.h"
#include "Components/CapsuleComponent.h"
#include "DreyCharacter.h"
#include "DreyGameState.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"

using EPhase = EDreyNibblerPhase;

namespace
{
    constexpr float BaseRadius = 18.f;
    constexpr float BaseHalfHeight = 24.f;
}

ADreyNibbler::ADreyNibbler()
{
    bReplicates = true;
    PrimaryActorTick.bCanEverTick = true;
    AIControllerClass = AAIController::StaticClass();
    AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
    bUseControllerRotationYaw = false;
    GetCapsuleComponent()->InitCapsuleSize(BaseRadius, BaseHalfHeight);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
    GetCharacterMovement()->MaxStepHeight = 16;
    GetCharacterMovement()->MaxAcceleration = 6000;
    GetCharacterMovement()->BrakingDecelerationWalking = 6000;
    GetCharacterMovement()->RotationRate = FRotator(0, 900, 0);
    Visual = CreateDefaultSubobject<UNibblerVisualComponent>(TEXT("NibblerVisual"));
}

ADreyNibbler* ADreyNibbler::Spawn(UWorld* World, FVector Feet, bool bMutant)
{
    return SpawnAt(World, Feet, StaticClass(), bMutant);
}

ADreySquirrel* ADreySquirrel::Spawn(UWorld* World, FVector Feet)
{
    return Cast<ADreySquirrel>(SpawnAt(World, Feet, StaticClass(), false));
}

ADreyNibbler* ADreyNibbler::SpawnAt(UWorld* World, FVector Feet, TSubclassOf<ADreyNibbler> Species, bool bMutant)
{
    if (!World || World->GetNetMode() == NM_Client)
    {
        return nullptr;
    }
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;
    auto* Animal = World->SpawnActor<ADreyNibbler>(Species, Feet + FVector(0, 0, BaseHalfHeight + 2), FRotator(0, 180, 0), Params);
    if (Animal)
    {
        Animal->Enter(bMutant ? EPhase::Chase : EPhase::Forage);
        Animal->UpdateSize(0);
    }
    return Animal;
}

ADreyNibbler* ADreyNibbler::LaunchBrood(UWorld* World, FVector Mouth, FVector Velocity)
{
    if (!World || World->GetNetMode() == NM_Client)
    {
        return nullptr;
    }

    // A mouth can overlap the queen. Ignore bodies in flight, keep real floor and wall sweeps.
    const FTransform Pose(FRotator(0, Velocity.Rotation().Yaw, 0), Mouth);
    auto* Animal = World->SpawnActorDeferred<ADreyNibbler>(StaticClass(), Pose, nullptr, nullptr,
        ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
    if (!Animal)
    {
        return nullptr;
    }
    auto* Capsule = Animal->GetCapsuleComponent();
    Capsule->SetCapsuleSize(BaseRadius * DreySize::MutantScale, BaseHalfHeight * DreySize::MutantScale);
    Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
    Animal->State.bBroodAirborne = true;
    Animal->FinishSpawning(Pose);
    if (!IsValid(Animal))
    {
        return nullptr;
    }

    Animal->Enter(EPhase::Chase);
    Animal->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
    Animal->LaunchCharacter(Velocity, true, true);
    return Animal;
}

void ADreyNibbler::Landed(const FHitResult& Hit)
{
    Super::Landed(Hit);
    if (HasAuthority() && State.bBroodAirborne)
    {
        State.bBroodAirborne = false;
        GetCharacterMovement()->StopMovementImmediately();
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
        Enter(EPhase::Chase);
        NextBite = State.Started + .35;
        UE_LOG(LogTemp, Display, TEXT("Blackpine: brood landed %s at %s t=%.3f"), *GetName(),
            *Hit.ImpactPoint.ToString(), State.Started);
    }
}

void ADreyNibbler::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADreyNibbler, Wound);
    DOREPLIFETIME(ADreyNibbler, State);
}

void ADreyNibbler::OnRep_State(const FDreyNibblerState& Previous)
{
    if (State.bBroodAirborne != Previous.bBroodAirborne)
    {
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, State.bBroodAirborne ? ECR_Ignore : ECR_Block);
    }
}

bool ADreyNibbler::IsHostile() const
{
    return State.Phase == EPhase::Chase || State.Phase == EPhase::Attack;
}

void ADreyNibbler::Face(const FVector& Point)
{
    SetActorRotation(FRotator(0, (Point - GetActorLocation()).Rotation().Yaw, 0));
}

void ADreyNibbler::FleeTo(FVector Feet)
{
    if (HasAuthority() && State.Phase == EPhase::Forage)
    {
        Escape = Feet;
        Face(Feet);
        Enter(EPhase::Flee);
    }
}

void ADreyNibbler::BeginTurn(APawn* Witness)
{
    if (HasAuthority() && !IsA<ADreySquirrel>() && State.Phase == EPhase::Forage && IsValid(Witness))
    {
        Target = Cast<ADreyCharacter>(Witness);
        Face(Witness->GetActorLocation());
        Enter(EPhase::Turn);
    }
}

void ADreyNibbler::Enter(EPhase Phase)
{
    if (Controller)
    {
        Controller->StopMovement();
    }
    State.Phase = Phase;
    State.Started = GetWorld()->GetTimeSeconds();
    RepathAt = 0;
    auto* Motion = GetCharacterMovement();
    Motion->bOrientRotationToMovement = Phase == EPhase::Flee || Phase == EPhase::Chase;
    Motion->MaxWalkSpeed = Phase == EPhase::Attack ? 850 : Phase == EPhase::Flee ? 475 : 625;
    if (Phase == EPhase::Attack)
    {
        bBit = false;
        NextBite = State.Started + 1.65;
        if (Target.IsValid())
        {
            Face(Target->GetActorLocation());
        }
    }
    if (Phase == EPhase::Turn || Phase == EPhase::Forage)
    {
        Motion->StopMovementImmediately();
    }
    ForceNetUpdate();
    UE_LOG(LogTemp, Verbose, TEXT("%s phase=%s start=%.3f"), *GetName(),
        *StaticEnum<EPhase>()->GetNameStringByValue(int64(Phase)), State.Started);
}

void ADreyNibbler::MoveTowards(const FVector& Goal)
{
    auto* AI = Cast<AAIController>(Controller);
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now >= RepathAt)
    {
        RepathAt = Now + 0.4;
        bSteer = !AI || AI->MoveToLocation(Goal, 12.f, false, true, true, false)
            != EPathFollowingRequestResult::RequestSuccessful;
    }
    if (bSteer || (AI && AI->GetMoveStatus() == EPathFollowingStatus::Idle))
    {
        AddMovementInput((Goal - GetActorLocation()).GetSafeNormal2D());
    }
}

void ADreyNibbler::FindTarget()
{
    double Best = FMath::Square(8500.0);
    Target.Reset();
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        auto* Crew = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (Crew && Crew->IsAlive())
        {
            const double Distance = FVector::DistSquared(GetActorLocation(), Crew->GetActorLocation());
            if (Distance < Best)
            {
                Best = Distance;
                Target = Crew;
            }
        }
    }
}

void ADreyNibbler::Think(float Elapsed)
{
    const double Now = GetWorld()->GetTimeSeconds();
    if (State.Phase == EPhase::Forage)
    {
        return;
    }
    if (State.Phase == EPhase::Flee)
    {
        if (Elapsed > 3 || FVector::Dist2D(GetActorLocation(), Escape) < 35)
        {
            Enter(EPhase::Forage);
        }
        else
        {
            MoveTowards(Escape);
        }
        return;
    }
    if (State.Phase == EPhase::Turn)
    {
        if (Elapsed >= DreyTurn::Launch)
        {
            if (!Target.IsValid() || !Target->IsAlive())
            {
                FindTarget();
            }
            Enter(Target.IsValid() ? EPhase::Attack : EPhase::Chase);
        }
        return;
    }
    if (State.Phase == EPhase::Chase)
    {
        if (Now >= RepathAt || !Target.IsValid() || !Target->IsAlive())
        {
            FindTarget();
        }
        if (!Target.IsValid())
        {
            if (Controller)
            {
                Controller->StopMovement();
            }
            return;
        }
        const FVector Feet = Target->GetCharacterMovement()->GetActorFeetLocation();
        if (Now >= NextBite && FVector::Dist(GetActorLocation(), Feet) < 250)
        {
            Enter(EPhase::Attack);
        }
        else
        {
            MoveTowards(Feet);
        }
        return;
    }

    // Commit to the launch direction. A sidestep or jump can avoid contact.
    if (Elapsed >= DreyTurn::Attack)
    {
        Enter(EPhase::Chase);
        return;
    }
    if (Elapsed < 0.48f)
    {
        AddMovementInput(GetActorForwardVector());
    }
    if (!bBit && Elapsed >= 0.12f && Elapsed < 0.56f && Target.IsValid() && Target->IsAlive())
    {
        const FVector Delta = Target->GetCharacterMovement()->GetActorFeetLocation() - GetActorLocation();
        if (Delta.Size2D() <= 83 && Delta.Z >= -68 && Delta.Z <= 35 &&
            FVector::DotProduct(GetActorForwardVector(), Delta) >= 0 &&
            !GetWorld()->LineTraceTestByChannel(GetActorLocation(), Target->GetActorLocation(),
                ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(Bite), false, this)))
        {
            bBit = true;
            Target->Hurt(10);
        }
    }
}

void ADreyNibbler::UpdateSize(float Elapsed)
{
    auto* Capsule = GetCapsuleComponent();
    const float Scale = DreySize::SmallScale(State.Phase, Elapsed);
    const float Height = BaseHalfHeight * Scale;
    const float Rise = Height - Capsule->GetUnscaledCapsuleHalfHeight();
    if (FMath::IsNearlyZero(Rise)) return;

    // The host keeps the feet planted. Peers get the centre through replicated movement.
    if (HasAuthority()) AddActorWorldOffset(FVector(0, 0, Rise));
    Capsule->SetCapsuleSize(BaseRadius * Scale, Height);
}

void ADreyNibbler::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const auto* Game = GetWorld()->GetGameState();
    if (!Game)
    {
        return;
    }
    const double Now = Game->GetServerWorldTimeSeconds();
    if (HasAuthority())
    {
        if (!State.bBroodAirborne)
        {
            Think(Now - State.Started);
        }
        else if (Now - State.Started > 4.0)
        {
            // Only a lost flight (for example, falling out of the world) can expire this way.
            UE_LOG(LogTemp, Warning, TEXT("Blackpine: brood flight expired %s"), *GetName());
            Destroy();
            return;
        }
    }
    const float Elapsed = FMath::Max(0.0, Now - State.Started);
    UpdateSize(Elapsed);
    if (GetNetMode() != NM_DedicatedServer)
    {
        // Borrow just the airborne part of the lunge. Keep the actual phase out of Attack.
        if (State.bBroodAirborne)
        {
            Visual->UpdatePose(EPhase::Attack, .18f + .24f * FMath::Clamp(Elapsed / 1.4f, 0.f, 1.f));
        }
        else
        {
            Visual->UpdatePose(State.Phase, Elapsed);
        }
        Visual->ApplyWound(Wound);
        DreyAudio::UpdateNibbler(this, State.Phase, Elapsed);
    }
}

FVector ADreyNibbler::HeadLocation() const
{
    return Visual->GetHeadLocation();
}

void ADreyNibbler::HitByPlayer(ADreyCharacter& Player, EDreyNibblerHit Hit, int32 Damage, FVector ImpactPoint, FVector Direction)
{
    if (!HasAuthority() || !IsHostile() || Health <= 0 || Damage <= 0)
    {
        return;
    }
    Health -= Damage;
    Wound.Record(*this, ImpactPoint, Direction, float(Health) / MaxHealth);
    ForceNetUpdate();
    if (Health <= 0)
    {
        if (auto* Stats = Player.GetPlayerState<ADreyPlayerState>())
        {
            ++Stats->Kills;
        }
        if (auto* Game = GetWorld()->GetGameState<ADreyGameState>())
        {
            const bool bHeadshot = Hit == EDreyNibblerHit::Head;
            Game->PlayCreatureDeath(bHeadshot ? HeadLocation() : GetActorLocation(), bHeadshot, false);
        }
        // Send the world direction once so a peer's interpolated facing cannot steer the launch.
        LeaveBody(Wound, Hit == EDreyNibblerHit::Kick ? Direction : FVector::ZeroVector);
        Destroy();
    }
}

void ADreyNibbler::LeaveBody_Implementation(FDreyWound FinalWound, FVector_NetQuantizeNormal KickDirection)
{
    if (GetNetMode() != NM_DedicatedServer)
    {
        DreyAudio::PlayDeathCall(this);
        Visual->LeaveBody(FinalWound, KickDirection);
    }
}
