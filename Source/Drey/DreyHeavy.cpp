#include "DreyHeavy.h"
#include "DreyPlayerState.h"
#include "DreyAcidPool.h"
#include "GameFramework/RootMotionSource.h"
#include "NavigationSystem.h"

#include "AIController.h"
#include "Audio/DreyAudio.h"
#include "Brood/HeavyVisualComponent.h"
#include "Blackpine/BlackpineEncounters.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "DreyCharacter.h"
#include "DreyGameState.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Navigation/PathFollowingComponent.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

using EQueen = EDreyQueenAction;

namespace
{
    constexpr float SpringGravity = 2.4f;

    // 15,000 damage per pilot to repel, about 92 seconds of focused fire. See Loadouts.md.
    constexpr int32 MatriarchHealthPerPilot = 25000;
    constexpr int32 RetreatPercent = 40;
    constexpr float SpitStandOff = 1800.f;
    constexpr float SpitTime = 1.12f;
    constexpr float ChargeStart = 1.61f;
    constexpr float ChargeSpeed = 1200.f;
    constexpr float ChargeEnd = ChargeStart + 1800.f / ChargeSpeed;

    FVector SpitArc(const FVector& Start, const FVector& End, float T)
    {
        return FMath::Lerp(Start, End, T) + FVector(0, 0, 650 * T * (1 - T));
    }

    struct FHeavyProfile
    {
        float RigRadius, RigHalfHeight, Speed;
        int32 Health;
        float Reach, StrikeTime, Duration, Recovery, ImpactRadius;
        int32 Damage;
    };

    const FHeavyProfile& Profile(EDreyHeavyKind Kind)
    {
        // Ordered by EDreyHeavyKind, action clocks from the HeavyStudies clips.
        static const FHeavyProfile Profiles[] = {
            { 34, 41, 545, 120, 2000, DreySpring::Landing, DreySpring::Landing + DreySpring::Settle, 1.2f, 155, 25 },
            { 65, 78, 200, 3300,  1500, ChargeStart, ChargeEnd, 1.4f, 0, 30 },
            { 24, 43, 335, 180, 3200, 1.79f, 1.92f, 1.6f, 200, 15 },
            {140,187, 310, MatriarchHealthPerPilot,  520, DreyQueen::SwipeHit, DreyQueen::SwipeEnd, 1.0f, 600, 35 }
        };
        return Profiles[static_cast<uint8>(Kind)];
    }
}

ADreyHeavy::ADreyHeavy()
{
    bReplicates = true;
    PrimaryActorTick.bCanEverTick = true;
    AIControllerClass = AAIController::StaticClass();
    AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
    bUseControllerRotationYaw = false;
    const auto& Body = Profile(Kind);
    const float Scale = DreySize::HeavyScale(Kind);
    GetCapsuleComponent()->InitCapsuleSize(Body.RigRadius * Scale, Body.RigHalfHeight * Scale);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
    GetCharacterMovement()->RotationRate = FRotator(0, 450, 0);
    GetCharacterMovement()->bOrientRotationToMovement = true;
    GetCharacterMovement()->MaxAcceleration = 7000;
    GetCharacterMovement()->BrakingDecelerationWalking = 6000;
    // Springheel is the default kind. A proxy may never receive a change notification for it.
    GetCharacterMovement()->GravityScale = SpringGravity;
    Visual = CreateDefaultSubobject<UHeavyVisualComponent>(TEXT("HeavyVisual"));

    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Light(TEXT("/Game/Effects/CreatureDeath/M_CombatGlow.M_CombatGlow"));
    Glob = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Glob"));
    Glob->SetupAttachment(GetRootComponent());
    Glob->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Glob->SetCanEverAffectNavigation(false);
    Glob->SetStaticMesh(Sphere.Object);
    Glob->SetMaterial(0, Light.Object);
    Glob->SetCastShadow(false);
    Glob->SetReceivesDecals(false);
    Glob->SetRelativeScale3D(FVector(.49,.31,.31));
    Glob->SetVisibility(false);
}

void ADreyHeavy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADreyHeavy, Wound);
    DOREPLIFETIME(ADreyHeavy, Kind);
    DOREPLIFETIME(ADreyHeavy, Move);
}

void ADreyHeavy::ConfigureBody()
{
    const auto& Body = Profile(Kind);
    const float Scale = DreySize::HeavyScale(Kind);
    GetCapsuleComponent()->SetCapsuleSize(Body.RigRadius * Scale, Body.RigHalfHeight * Scale);
    GetCharacterMovement()->MaxWalkSpeed = Body.Speed;
    // A steeper arc clears the swarm while keeping the original 0.76 second airtime.
    GetCharacterMovement()->GravityScale = Kind == EDreyHeavyKind::Springheel ? SpringGravity : 1.f;
    GetCharacterMovement()->MaxStepHeight = FMath::Min(44.f, Body.RigHalfHeight * Scale * 0.65f);
    if (Kind == EDreyHeavyKind::Matriarch)
    {
        // The wide capsule can roll onto the lip of a crate even without a step-up.
        auto* Movement = GetCharacterMovement();
        Movement->MaxStepHeight = 18.f; // The pad rises 9 cm at the south entrance.
        Movement->bUseFlatBaseForFloorChecks = true;
        Movement->PerchRadiusThreshold = Body.RigRadius * Scale * .8f;
        Movement->SetWalkableFloorAngle(22.f);
    }
    if (Kind == EDreyHeavyKind::Gallnut)
    {
        if (GetNetMode() == NM_DedicatedServer || GlobLight) return;
        Glob->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(1.6, 15, .04));

        GlobLight = NewObject<UPointLightComponent>(this);
        GlobLight->SetupAttachment(Glob);
        GlobLight->SetVisibility(false);
        GlobLight->SetCastShadows(false);
        GlobLight->SetLightColor(FLinearColor(.12f, 1.f, .01f));
        GlobLight->SetIntensityUnits(ELightUnits::Candelas);
        GlobLight->SetIntensity(115.f);
        GlobLight->SetAttenuationRadius(430.f);
        GlobLight->SetVolumetricScatteringIntensity(.35f);
        GlobLight->RegisterComponent();

        Spray = NewObject<UInstancedStaticMeshComponent>(this);
        Spray->SetupAttachment(GetRootComponent());
        Spray->SetStaticMesh(Glob->GetStaticMesh());
        Spray->SetMaterial(0, Glob->GetMaterial(0));
        Spray->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Spray->SetCanEverAffectNavigation(false);
        Spray->SetCastShadow(false);
        Spray->SetVisibility(false);
        Spray->RegisterComponent();
        for (int32 I = 0; I < 7; ++I) Spray->AddInstance(FTransform::Identity);
    }
}

ADreyHeavy* ADreyHeavy::Spawn(ABlackpineEncounters& Director, FVector Feet, EDreyHeavyKind Species)
{
    UWorld* World = Director.GetWorld();
    if (!World || World->GetNetMode() == NM_Client)
    {
        return nullptr;
    }
    const auto& Body = Profile(Species);
    FHitResult Ground;
    if (!World->LineTraceSingleByObjectType(Ground, Feet + FVector(0,0,165), Feet - FVector(0,0,250),
        FCollisionObjectQueryParams(ECC_WorldStatic)))
    {
        return nullptr;
    }
    const FTransform Pose(FRotator(0, 180, 0), Ground.ImpactPoint + FVector(0, 0, Body.RigHalfHeight * DreySize::HeavyScale(Species) + 4));
    auto* Enemy = World->SpawnActorDeferred<ADreyHeavy>(StaticClass(), Pose, nullptr, nullptr,
        ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding);
    if (!Enemy)
    {
        return nullptr;
    }
    Enemy->Kind = Species;
    Enemy->ConfigureBody();
    const int32 Pilots = Species == EDreyHeavyKind::Matriarch ? FMath::Clamp(World->GetNumPlayerControllers(), 1, 4) : 1;
    Enemy->MaxHealth = Body.Health * Pilots;
    Enemy->Health = Enemy->MaxHealth;
    Enemy->Move.Started = World->GetTimeSeconds();
    if (Species == EDreyHeavyKind::Gallnut)
    {
        Enemy->NextAction = Enemy->Move.Started + 1.5;
    }
    Enemy->FinishSpawning(Pose);
    if (!IsValid(Enemy))
    {
        return nullptr;
    }
    if (Species == EDreyHeavyKind::Matriarch)
    {
        Enemy->bAlwaysRelevant = true;
        Enemy->Encounters = &Director;
        // Enter along the clear southern lane. The distant roar is the wind-up.
        const double Now = World->GetTimeSeconds();
        Enemy->bEntrance = true;
        Enemy->NextRush = Now + 10.;
        Enemy->NextAction = Now + 2.;
        Enemy->SelectTarget(Now);
        Enemy->SetActorRotation(FRotator(0, -90, 0));
        Enemy->GetCharacterMovement()->bOrientRotationToMovement = false;
        Enemy->Move.bActing = true;
        Enemy->Move.QueenAction = EQueen::Charge;
        Enemy->Move.Started = Now - DreyQueen::ChargeStart + .25;
        Enemy->ForceNetUpdate();
        if (auto* Game = World->GetGameState<ADreyGameState>())
        {
            Game->UpdateBonus(EDreyBonus::Active);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("Drey heavy %s spawned %s hp=%d"), *UEnum::GetValueAsString(Species), *Enemy->GetActorLocation().ToString(), Enemy->Health);
    return Enemy;
}

// Keep the nearest target for pursuit. When a ranged attack is due, look past
// the closest player so one person at her feet cannot suppress every warning.
EQueen ADreyHeavy::SelectTarget(double Now)
{
    const bool bChoosing = Kind == EDreyHeavyKind::Matriarch && Now >= NextAction &&
        GetCharacterMovement()->IsMovingOnGround();
    const auto* Director = Encounters.Get();
    BroodCount = bChoosing && Now >= NextBrood && Director ? Director->BroodCapacity() : 0;
    Target.Reset();
    double Nearest = FMath::Square(9000.0);
    const FVector Feet = GetCharacterMovement()->GetActorFeetLocation();
    ADreyCharacter* Best = nullptr;
    EQueen Choice = EQueen::None;
    double BestRange = 0;
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        auto* Player = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (!Player || !Player->IsAlive())
        {
            continue;
        }
        const double Distance = FVector::DistSquared(Player->GetActorLocation(), GetActorLocation());
        if (Distance < Nearest)
        {
            Nearest = Distance;
            Target = Player;
        }
        if (!bChoosing)
        {
            continue;
        }
        const FVector Delta = Player->GetCharacterMovement()->GetActorFeetLocation() - Feet;
        const double Range = Delta.Size2D();
        EQueen Attack = EQueen::None;
        if (BroodCount > 0 && Range >= 700 && Range <= 2600)
        {
            Attack = EQueen::Brood;
        }
        else if (Now >= NextRush && Range >= 750 && Range <= 1800 && FMath::Abs(Delta.Z) < 125)
        {
            Attack = EQueen::Charge;
        }
        else if (Range <= Profile(Kind).Reach && FMath::Abs(Delta.Z) < 200)
        {
            Attack = EQueen::Swipe;
        }
        const bool bPreferPrevious = Best && (Choice == Attack ? Range >= BestRange : Attack == EQueen::Swipe);
        if (Attack == EQueen::None || bPreferPrevious ||
            GetWorld()->LineTraceTestByObjectType(GetActorLocation(), Player->GetActorLocation(),
                FCollisionObjectQueryParams(ECC_WorldStatic)))
        {
            continue;
        }
        Choice = Attack;
        Best = Player;
        BestRange = Range;
    }
    if (Best)
    {
        Target = Best;
    }
    return Choice;
}

void ADreyHeavy::SteerMatriarch(FVector Destination)
{
    SteerGoal = Destination;
    const FVector Delta = Destination - GetActorLocation();
    const FVector Forward = Delta.GetSafeNormal2D();
    const double Range = Delta.Size2D();
    // Pad navigation is baked for human-sized agents. Search a short fan
    // with the queen's own footprint so she can skirt the mast and crates.
    // Hold the chosen side until the direct line opens again.
    const FVector Start = GetActorLocation();
    const auto* Capsule = GetCapsuleComponent();
    const FCollisionShape Hull = FCollisionShape::MakeCapsule(
        Capsule->GetScaledCapsuleRadius() - 4.f, Capsule->GetScaledCapsuleHalfHeight() - 19.f);
    const FCollisionObjectQueryParams Terrain(ECC_WorldStatic);
    const double LookAhead = FMath::Clamp(Range - 350., 170., 435.);
    auto Clear = [&](FVector Direction)
    {
        return !GetWorld()->SweepTestByObjectType(Start, Start + Direction * LookAhead,
            FQuat::Identity, Terrain, Hull);
    };
    if (!Clear(Forward))
    {
        const float Side = FlankSign;
        for (double Angle : {40., 75., 100., 130., 165.})
        {
            bool bFound = false;
            for (float Sign : {Side, -Side})
            {
                const FVector Direction = Forward.RotateAngleAxis(Angle * Sign, FVector::UpVector);
                if (!Clear(Direction)) continue;
                SteerGoal = Start + Direction * LookAhead;
                FlankSign = Sign;
                bFound = true;
                break;
            }
            if (bFound) break;
        }
    }
}

void ADreyHeavy::Retreat(double Now)
{
    // Run through the nearest break in the pad perimeter. Give the large capsule
    // the same clearance around crates as pursuit, even if the crew blocks the exit.
    if (Now >= NextPath)
    {
        NextPath = Now + .12;
        const FVector Gap = Move.Focus;
        const FVector Centre = GetWorld()->GetGameState<ADreyGameState>()->LocationOf(EDreyGoal::Shuttle);
        const FVector Out = (Gap - Centre).GetSafeNormal2D();
        if (FVector::DotProduct(GetActorLocation() - Centre, Out) < 3100.)
        {
            SteerMatriarch(Gap);
        }
        else
        {
            // Beyond the deck the forest bank would steer her back towards the crew.
            SteerGoal = GetActorLocation() + Out * 1200;
            NextPath = Now + 8.;
            SetLifeSpan(1.f);
        }
    }
    AddMovementInput((SteerGoal - GetActorLocation()).GetSafeNormal2D());
}

void ADreyHeavy::Pursue(double Now)
{
    const auto& Body = Profile(Kind);
    if (Now >= NextPath)
    {
        NextPath = Now + .4;
        const EQueen QueenAction = SelectTarget(Now);
        auto* AI = Cast<AAIController>(Controller);
        bSteer = false;
        if (!Target.IsValid())
        {
            if (AI)
            {
                AI->StopMovement();
            }
            return;
        }

        const bool bQueen = Kind == EDreyHeavyKind::Matriarch;
        const FVector Feet = Target->GetCharacterMovement()->GetActorFeetLocation();
        const FVector Delta = Feet - GetCharacterMovement()->GetActorFeetLocation();
        const double Range = Delta.Size2D();
        const FVector Forward = Delta.GetSafeNormal2D();
        const bool bSpring = Kind == EDreyHeavyKind::Springheel;
        const bool bSpit = Kind == EDreyHeavyKind::Gallnut;
        const bool bRam = Kind == EDreyHeavyKind::Bulwark;
        const bool bRetreat = bSpit && Range < SpitStandOff;
        const bool bCanLeap = !bSpring || (GetCharacterMovement()->IsMovingOnGround() && FMath::Abs(Delta.Z) < 200);
        const bool bInRange = Range <= Body.Reach;
        const bool bClear = bQueen ? QueenAction != EQueen::None :
            bInRange && !GetWorld()->LineTraceTestByChannel(GetActorLocation(),
            Target->GetActorLocation(), ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(HeavySight), false, this));

        // Use recovery to circle out for another leap. Keep long, clear approaches open.
        if (bSpring && Range < 1450 && FlankUntil == 0)
        {
            FlankUntil = Now + 1.2;
            FlankSign = FMath::RandBool() ? 1.f : -1.f;
        }
        const bool bFlanking = bSpring && (Now < FlankUntil || Range < 500.);
        if (bSpring && Move.bDisengaging != bFlanking)
        {
            // A swarm surrounding the player must not pin a Springheel at their feet.
            Move.bDisengaging = bFlanking;
            GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, bFlanking ? ECR_Ignore : ECR_Block);
            ForceNetUpdate();
        }
        FVector Aim = Feet;
        if (Now >= NextAction && bClear && !bRetreat && !bFlanking && bCanLeap &&
            (!bRam || (GetCharacterMovement()->IsMovingOnGround() && FMath::Abs(Delta.Z) < 100 + Range * .32)) &&
            (!bSpit || FindAcidTarget(Aim)))
        {
            if (AI)
            {
                AI->StopMovement();
            }
            GetCharacterMovement()->StopMovementImmediately();
            GetCharacterMovement()->bOrientRotationToMovement = false;
            SetActorRotation(FRotator(0, Delta.Rotation().Yaw, 0));
            Move.Started = Now;
            Move.bActing = true;
            Move.QueenAction = QueenAction;
            Move.Focus = Aim;
            Move.SpringLanded = 0.f;
            bLaunched = false;
            bStruck = false;
            if (bSpit)
            {
                NextAction = Now + FMath::FRandRange(10.f, 15.f);
            }
            if (bQueen)
            {
                if (QueenAction == EQueen::Brood)
                {
                    BroodIndex = 0;
                    NextBrood = Now + 13.0;
                }
                else if (QueenAction == EQueen::Charge)
                {
                    NextRush = Now + 10.0;
                }
                UE_LOG(LogTemp, Verbose, TEXT("Matriarch warning %s target=%s range=%.0f t=%.3f"),
                    *UEnum::GetValueAsString(QueenAction), *Target->GetName(), Range, Now);
            }
            else
            {
                UE_LOG(LogTemp, Verbose, TEXT("%s warning %s focus=%s t=%.3f range=%.0f"),
                    *UEnum::GetValueAsString(Kind), *GetName(), *Aim.ToString(), Now, Range);
            }
            ForceNetUpdate();
            return;
        }

        if (bSpit && !bRetreat && bClear && Now < NextAction)
        {
            NextPath = FMath::Min(NextPath, NextAction);
            if (AI) AI->StopMovement();
            SetActorRotation(FRotator(0, Delta.Rotation().Yaw, 0));
            return;
        }

        // Keep the shoulder wind-up in view instead of walking into a player during recovery.
        if (bQueen && Range <= Body.Reach && Now < NextAction)
        {
            if (AI)
            {
                AI->StopMovement();
            }
            return;
        }

        SteerGoal = Feet;
        if (bQueen)
        {
            if (AI) AI->StopMovement();
            SteerMatriarch(Feet);
            bSteer = true;
        }
        else if (bFlanking || (bSpit && bInRange))
        {
            // Gallnuts back out even when the shot is ready. With a blocked arc,
            // move across the lane for a new angle instead of chasing the target.
            const FVector Side(-Forward.Y, Forward.X, 0);
            auto* Nav = UNavigationSystemV1::GetCurrent(GetWorld());
            FNavLocation Projected;
            bool bFound = false;
            const FVector Here = Feet - Delta;
            const FVector Centre = bFlanking ? Feet - Forward * FMath::Max(600., Range) :
                bRetreat ? Here - Forward * 650 : Here + Forward * FMath::Min(350., Range - SpitStandOff);
            auto TryPoint = [&](const FVector& Point, float Sign)
            {
                if (!Nav || !Nav->ProjectPointToNavigation(Point, Projected, FVector(300,300,350))) return false;
                if (bSpit && FVector::Dist2D(Projected.Location, Feet) <
                    (bRetreat ? Range + 150 : SpitStandOff)) return false;
                SteerGoal = Projected.Location;
                if (Sign != 0.f) FlankSign = Sign;
                return true;
            };
            for (float Sign : {FlankSign, -FlankSign, 0.f})
            {
                bFound = TryPoint(Centre + Side * (Sign * (bRetreat ? 330 : 640)), Sign);
                if (bFound) break;
            }
            // A wall behind a retreating Gallnut can leave only the sides open.
            if (bRetreat && !bFound)
            {
                bFound = TryPoint(Here + Side * (FlankSign * 850), FlankSign) ||
                    TryPoint(Here - Side * (FlankSign * 850), -FlankSign);
            }
            if (bSpit && !bFound)
            {
                if (AI) AI->StopMovement();
                return;
            }
        }
        if (!bQueen)
            bSteer = !AI || AI->MoveToLocation(SteerGoal, 30.f, true, true, true, false) == EPathFollowingRequestResult::Failed;
    }
    if (bSteer && Target.IsValid())
    {
        AddMovementInput((SteerGoal - GetActorLocation()).GetSafeNormal2D());
    }
}

// Reject unsupported landing points and arcs through scenery before playing the spit cue.
bool ADreyHeavy::FindAcidTarget(FVector& Aim)
{
    const FCollisionObjectQueryParams Terrain(ECC_WorldStatic);
    if (!GetWorld()->LineTraceSingleByObjectType(AcidFloor, Aim + FVector(0,0,45), Aim - FVector(0,0,500), Terrain) ||
        !GetCharacterMovement()->IsWalkable(AcidFloor))
    {
        return false;
    }
    Aim = AcidFloor.ImpactPoint;
    const FVector Start = GetActorLocation() + FVector(0,0,36);
    FVector From = Start;
    for (int32 Step = 1; Step <= 8; ++Step)
    {
        const FVector To = SpitArc(Start, Aim + FVector(0,0,8), Step / 8.f);
        if (GetWorld()->LineTraceTestByObjectType(From, To, Terrain))
        {
            return false;
        }
        From = To;
    }
    return true;
}

void ADreyHeavy::OnChargeHit(AActor* SelfActor, AActor* OtherActor, FVector NormalImpulse, const FHitResult& Hit)
{
    // A raised floor strip has a vertical face even when the capsule rolls over its top.
    // Check the capsule normal too, so a walkable seam doesn't cancel the whole charge.
    if (!Cast<APawn>(OtherActor) && Hit.Normal.Z < .7 && Hit.ImpactNormal.Z < .7 &&
        FVector::DotProduct(ChargeDirection, Hit.ImpactNormal) < -.1)
    {
        // Only the carried player's own blocking impact qualifies, once per charge.
        if (auto* Player = Cast<ADreyCharacter>(SelfActor); !bChargeBlocked && Player && Carried.Contains(Player))
        {
            Player->Hurt(15, true);
        }
        bChargeBlocked = true;
        UE_LOG(LogTemp, Verbose, TEXT("%s blocked %s by %s at %s"),
            *UEnum::GetValueAsString(Kind), *GetNameSafe(SelfActor),
            *GetNameSafe(OtherActor), *Hit.ImpactPoint.ToString());
    }
}

uint16 ADreyHeavy::Drive(ACharacter& Body, float Seconds)
{
    Body.OnActorHit.AddUniqueDynamic(this, &ADreyHeavy::OnChargeHit);
    auto Motion = MakeShared<FRootMotionSource_ConstantForce>();
    Motion->InstanceName = TEXT("DreyCharge");
    Motion->Priority = 4; // A player roll has priority 5.
    Motion->AccumulateMode = ERootMotionAccumulateMode::Override;
    // Steer the heavy through its replicated yaw. A passenger keeps the impact
    // heading in world space so looking around cannot steer the Bulwark.
    Motion->bInLocalSpace = &Body == this;
    Motion->Force = (Motion->bInLocalSpace ? FVector::ForwardVector : ChargeDirection) * ChargeSpeed;
    Motion->Duration = Seconds;
    Motion->Settings.SetFlag(ERootMotionSourceSettingsFlags::IgnoreZAccumulate);
    Motion->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::SetVelocity;
    Motion->FinishVelocityParams.SetVelocity = FVector::ZeroVector;
    return Body.GetCharacterMovement()->ApplyRootMotionSource(Motion);
}

void ADreyHeavy::Release(ACharacter& Body, uint16 MotionId)
{
    Body.OnActorHit.RemoveDynamic(this, &ADreyHeavy::OnChargeHit);
    Body.GetCharacterMovement()->RemoveRootMotionSourceByID(MotionId);
}

void ADreyHeavy::TurnTowardsTarget(float DegreesPerSecond)
{
    FVector Aim = Target->GetActorLocation() - GetActorLocation();
    const FVector Runner = Target->GetVelocity().GetClampedToMaxSize2D(800.);
    if (Move.QueenAction == EQueen::Brood)
    {
        // Face across the runner's path by roughly one flight. Keep the mouth
        // pointing forward even if the player sprints straight towards her.
        const FVector Side = FVector::CrossProduct(FVector::UpVector, Aim.GetSafeNormal2D());
        Aim += Side * FVector::DotProduct(Runner, Side) * 1.2;
    }
    else
    {
        // Predict half the closing time, capped below a Springheel's full flight.
        Aim += Runner * FMath::Min(.5, .5 * Aim.Size2D() / ChargeSpeed);
    }
    const float Yaw = FMath::FixedTurn(GetActorRotation().Yaw, Aim.Rotation().Yaw,
        DegreesPerSecond * GetWorld()->GetDeltaSeconds());
    SetActorRotation(FRotator(0, Yaw, 0));
}

bool ADreyHeavy::Charge(float Elapsed)
{
    if (!Target.IsValid() || !Target->IsAlive() || !Target->GetController())
    {
        return false;
    }
    const bool bQueen = Move.QueenAction == EQueen::Charge;
    const float Remaining = (bQueen ? DreyQueen::ChargeEnd : ChargeEnd) - Elapsed;
    if (!bLaunched)
    {
        const float Windup = bQueen ? DreyQueen::ChargeStart : ChargeStart;
        if (Elapsed < Windup)
        {
            if (!bEntrance && Elapsed < Windup - .18f)
            {
                TurnTowardsTarget(50.f);
            }
            return true;
        }
        if (Remaining <= 0 || !GetCharacterMovement()->IsMovingOnGround())
        {
            return false;
        }
        bChargeBlocked = false;
        ChargeDirection = GetActorForwardVector().GetSafeNormal2D();
        LastChargeLocation = GetActorLocation();
        bLaunched = true;
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
        ChargeMotion = Drive(*this, Remaining);
        UE_LOG(LogTemp, Verbose, TEXT("%s charge %s direction=%s elapsed=%.3f"),
            *UEnum::GetValueAsString(Kind),
            *GetName(), *ChargeDirection.ToString(), Elapsed);
    }

    for (auto It = Carried.CreateIterator(); It; ++It)
    {
        ADreyCharacter* Player = It.Key().Get();
        if (!Player || !Player->IsAlive() || !Player->GetController() || Player->IsDodging())
        {
            if (Player)
            {
                Release(*Player, It.Value());
            }
            It.RemoveCurrent();
        }
    }

    TArray<FHitResult> Contacts;
    const FVector Here = GetActorLocation();
    const auto* Capsule = GetCapsuleComponent();
    // Sweep the segment just travelled before steering for the next one.
    // Her lowered shoulders and forearms lead the body without widening the path.
    const FVector Front = bQueen ? Here + ChargeDirection * 155. : Here;
    GetWorld()->SweepMultiByObjectType(Contacts, LastChargeLocation, Front, FQuat::Identity,
        FCollisionObjectQueryParams(ECC_Pawn),
        FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius() + 18.f, Capsule->GetScaledCapsuleHalfHeight() + 18.f),
        FCollisionQueryParams(SCENE_QUERY_STAT(BulwarkCharge), false, this));
    for (const auto& Hit : Contacts)
    {
        auto* Player = Cast<ADreyCharacter>(Hit.GetActor());
        if (!Player || Touched.Contains(Player) ||
            FVector::DotProduct(Player->GetActorLocation() - LastChargeLocation, ChargeDirection) < 0 ||
            GetWorld()->LineTraceTestByObjectType(bQueen ? Here : Hit.Location, Player->GetActorLocation(), FCollisionObjectQueryParams(ECC_WorldStatic)))
        {
            continue;
        }
        // A dodge or spawn shield on contact consumes this charge's opportunity.
        Touched.Add(Player);
        if (!Player->CanBeHit())
        {
            continue;
        }
        Player->Hurt(bQueen ? 45 : Profile(Kind).Damage);
        UE_LOG(LogTemp, Verbose, TEXT("%s contact %s player=%s elapsed=%.3f"),
            *UEnum::GetValueAsString(Kind), *GetName(), *Player->GetName(), Elapsed);
        // The Matriarch stops at the first solid hit. Only a Bulwark carries players.
        if (bQueen)
        {
            bChargeBlocked = true;
            break;
        }
        if (Player->IsAlive() && Remaining > 0 && !bChargeBlocked)
        {
            Carried.Add(Player, Drive(*Player, Remaining));
        }
    }
    LastChargeLocation = Here;
    if (bChargeBlocked || Remaining <= 0 || !Target.IsValid() || !Target->IsAlive() ||
        !GetCharacterMovement()->GetRootMotionSourceByID(ChargeMotion).IsValid())
    {
        return false;
    }

    // Commit up close, on contact (including a roll), and for the scripted entrance.
    const double Ahead = FVector::DotProduct(Target->GetActorLocation() - Here, ChargeDirection);
    if (!bEntrance && Touched.IsEmpty() && Ahead > (bQueen ? 600. : 400.))
    {
        TurnTowardsTarget(bQueen ? 14.f : 18.f);
        ChargeDirection = GetActorForwardVector().GetSafeNormal2D();
    }
    if (bQueen)
    {
        // Probe the next step along the curve. The round capsule can ride up low cover.
        const FVector Start = GetCharacterMovement()->GetActorFeetLocation() + FVector(0, 0, 57);
        const float Step = ChargeSpeed * FMath::Min(Remaining, GetWorld()->GetDeltaSeconds()) + 10.f;
        const float Radius = Capsule->GetScaledCapsuleRadius() * .76f;
        if (GetWorld()->SweepTestByObjectType(Start, Start + ChargeDirection * Step,
            GetActorQuat(), FCollisionObjectQueryParams(ECC_WorldStatic),
            FCollisionShape::MakeBox(FVector(Radius, Radius, 34)),
            FCollisionQueryParams(SCENE_QUERY_STAT(QueenRun), false, this)))
        {
            bChargeBlocked = true;
            return false;
        }
    }
    return true;
}

void ADreyHeavy::EndCharge()
{
    if (!bLaunched || (Kind != EDreyHeavyKind::Bulwark && Move.QueenAction != EQueen::Charge))
    {
        return;
    }
    bLaunched = false;
    Release(*this, ChargeMotion);
    GetCharacterMovement()->StopMovementImmediately();
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    for (const auto& Pair : Carried)
    {
        if (ADreyCharacter* Player = Pair.Key.Get())
        {
            Release(*Player, Pair.Value);
        }
    }
    UE_LOG(LogTemp, Verbose, TEXT("%s stop %s blocked=%d elapsed=%.3f direction=%s"),
        *UEnum::GetValueAsString(Kind),
        *GetName(), bChargeBlocked, GetWorld()->GetTimeSeconds() - Move.Started, *ChargeDirection.ToString());
    Carried.Reset();
    Touched.Reset();
}

void ADreyHeavy::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    EndCharge();
    Super::EndPlay(EndPlayReason);
}

bool ADreyHeavy::Pounce()
{
    const auto* Movement = GetCharacterMovement();
    if (!Target.IsValid() || !Target->IsAlive() || !Movement->IsMovingOnGround()) return false;

    // Lead a steady runner once, at release. The trajectory is then fixed.
    const FVector Start = Movement->GetActorFeetLocation();
    const FVector Feet = Target->GetCharacterMovement()->GetActorFeetLocation();
    const FVector Lead = Target->GetVelocity().GetClampedToMaxSize2D(800.) * DreySpring::Flight;
    const FCollisionObjectQueryParams Terrain(ECC_WorldStatic);
    auto AimAt = [&](FVector Point)
    {
        const FVector Direction = (Point - Start).GetSafeNormal2D();
        // Land just short of the target, leaving the capsules room to separate.
        Point -= Direction * FMath::Min(85., FVector::Dist2D(Start, Point));
        FHitResult Floor;
        const double Travel = FVector::Dist2D(Start, Point);
        if (Travel < 275. || Travel > 2400. ||
            !GetWorld()->LineTraceSingleByObjectType(Floor, Point + FVector(0,0,130), Point - FVector(0,0,300), Terrain) ||
            !Movement->IsWalkable(Floor) || FMath::Abs(Floor.ImpactPoint.Z - Start.Z) > 240.) return false;
        Move.Focus = Floor.ImpactPoint;
        return true;
    };
    if (!AimAt(Feet + FVector(Lead.X, Lead.Y, 0)) && !AimAt(Feet)) return false;

    FVector LaunchVelocity = (FVector(Move.Focus) - Start) / DreySpring::Flight;
    LaunchVelocity.Z -= .5f * Movement->GetGravityZ() * DreySpring::Flight;
    SetActorRotation(FRotator(0, LaunchVelocity.Rotation().Yaw, 0));
    // Do not bounce off a pack or perch on a player. World collisions still sweep normally.
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
    bLaunched = true;
    LaunchCharacter(LaunchVelocity, true, true);
    ForceNetUpdate();
    UE_LOG(LogTemp, Verbose, TEXT("Springheel launch %s from=%s focus=%s velocity=%s t=%.3f"),
        *GetName(), *Start.ToString(), *Move.Focus.ToString(), *LaunchVelocity.ToString(), GetWorld()->GetTimeSeconds());
    return true;
}

void ADreyHeavy::Landed(const FHitResult& Hit)
{
    Super::Landed(Hit);
    if (!HasAuthority() || Kind != EDreyHeavyKind::Springheel || !Move.bActing || !bLaunched || bStruck) return;
    bStruck = true;
    Move.SpringLanded = float(GetWorld()->GetTimeSeconds() - Move.Started);
    GetCharacterMovement()->StopMovementImmediately();
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
    Impact();
    ForceNetUpdate();
    UE_LOG(LogTemp, Verbose, TEXT("Springheel landed %s at=%s elapsed=%.3f"),
        *GetName(), *Hit.ImpactPoint.ToString(), Move.SpringLanded);
}

void ADreyHeavy::ReleaseBrood(float Elapsed)
{
    auto* Director = Encounters.Get();
    if (!Director || BroodIndex >= BroodCount || !Target.IsValid() || !Target->IsAlive())
    {
        return;
    }
    TurnTowardsTarget(100.f);
    // Consume each slot once even if a landing is blocked or a frame spans two launches.
    while (BroodIndex < BroodCount && Elapsed >= DreyQueen::BroodStart + BroodIndex * DreyQueen::BroodInterval)
    {
        Director->SpitNibbler(*this, Visual->GetMouthLocation(), *Target, BroodIndex, BroodCount);
        ++BroodIndex;
    }
}

void ADreyHeavy::Act(float Elapsed)
{
    const auto& Body = Profile(Kind);
    const bool bSpringheel = Kind == EDreyHeavyKind::Springheel;
    const bool bCharging = Kind == EDreyHeavyKind::Bulwark || Move.QueenAction == EQueen::Charge;
    if (bCharging)
    {
        if (Charge(Elapsed))
        {
            return;
        }
        EndCharge();
        bEntrance = false;
    }
    else if (Move.QueenAction == EQueen::Brood)
    {
        ReleaseBrood(Elapsed);
        if (Elapsed < DreyQueen::BroodEnd)
        {
            return;
        }
    }
    else if (bSpringheel)
    {
        if (!bLaunched)
        {
            if (Elapsed < DreySpring::Takeoff)
            {
                if (Target.IsValid())
                {
                    const FVector Aim = Target->GetActorLocation() - GetActorLocation();
                    SetActorRotation(FRotator(0, Aim.Rotation().Yaw, 0));
                }
                return;
            }
            if (Pounce()) return;
        }
        else if (!bStruck || Elapsed < Move.SpringLanded + DreySpring::Settle)
        {
            return;
        }
    }
    else if (!bStruck && Elapsed >= Body.StrikeTime)
    {
        bStruck = true;
        Impact();
    }
    if (bCharging || bSpringheel || Elapsed >= Body.Duration)
    {
        Move.bActing = false;
        Move.QueenAction = EQueen::None;
        Move.Started = GetWorld()->GetTimeSeconds();
        if (Kind != EDreyHeavyKind::Gallnut)
        {
            NextAction = Move.Started + Body.Recovery;
        }
        FlankUntil = 0;
        NextPath = 0;
        GetCharacterMovement()->bOrientRotationToMovement = true;
        ForceNetUpdate();
    }
}

void ADreyHeavy::Impact()
{
    const auto& Body = Profile(Kind);
    if (Kind == EDreyHeavyKind::Gallnut)
    {
        if (auto* Game = GetWorld()->GetGameState<ADreyGameState>())
        {
            ADreyAcidPool::Land(*Game, AcidFloor, Body.Damage);
        }
        return;
    }
    const FVector Centre = GetActorLocation();
    int32 Count = 0;
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        auto* Player = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (!Player || !Player->CanBeHit())
        {
            continue;
        }
        const FVector Delta = Player->GetActorLocation() - Centre;
        // A planted claw sweep uses a horizontal 140-degree arc. The high capsule
        // centre would otherwise shrink its reach and allow hits behind her back.
        const bool bSwipe = Move.QueenAction == EQueen::Swipe;
        const bool bInReach = bSwipe
            ? Delta.Size2D() <= Body.ImpactRadius &&
              FMath::Abs(Player->GetCharacterMovement()->GetActorFeetLocation().Z -
                         GetCharacterMovement()->GetActorFeetLocation().Z) < 200 &&
              FVector::DotProduct(Delta.GetSafeNormal2D(), GetActorForwardVector()) >= .342
            : Delta.Size() <= Body.ImpactRadius;
        if (!bInReach)
        {
            continue;
        }
        const bool bBlocked = bSwipe
            ? GetWorld()->LineTraceTestByObjectType(Centre, Player->GetActorLocation(), FCollisionObjectQueryParams(ECC_WorldStatic))
            : GetWorld()->LineTraceTestByChannel(Centre, Player->GetActorLocation(), ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(HeavyImpact), false, this));
        if (!bBlocked)
        {
            Player->Hurt(Body.Damage);
            ++Count;
        }
    }
    UE_LOG(LogTemp, Verbose, TEXT("Drey heavy %s impact contacts=%d"), *UEnum::GetValueAsString(Kind), Count);
}

void ADreyHeavy::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished())
    {
        EndCharge();
        if (Game && Game->Finished())
        {
            if (HasAuthority() && Move.bActing)
            {
                Move.bActing = false;
                Move.QueenAction = EQueen::None;
                ForceNetUpdate();
            }
            if (Kind != EDreyHeavyKind::Gallnut)
            {
                GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
                if (GetNetMode() != NM_DedicatedServer)
                {
                    DreyAudio::UpdateHeavy(this, Kind, false, 0.f);
                }
            }
            SetActorTickEnabled(false);
        }
        Glob->SetVisibility(false);
        if (GlobLight) GlobLight->SetVisibility(false);
        if (Spray) Spray->SetVisibility(false);
        return;
    }
    const double Now = Game->GetServerWorldTimeSeconds();
    if (HasAuthority())
    {
        if (IsRetreating())
        {
            Retreat(Now);
        }
        else if (Move.bActing)
        {
            Act(Now - Move.Started);
        }
        else
        {
            Pursue(Now);
        }
    }
    if (GetNetMode() == NM_DedicatedServer)
    {
        return;
    }
    const float Elapsed = FMath::Max(0.0, Now - Move.Started);
    const bool bRunningCharge = Kind == EDreyHeavyKind::Bulwark && Move.bActing && Elapsed >= ChargeStart && Elapsed < ChargeEnd;
    const bool bVault = Kind == EDreyHeavyKind::Springheel && Move.bActing;
    if (!HasAuthority() && Kind != EDreyHeavyKind::Gallnut)
    {
        const bool bRush = Move.QueenAction == EQueen::Charge &&
            Elapsed >= DreyQueen::ChargeStart && Elapsed < DreyQueen::ChargeEnd;
        const bool bPouncing = bVault && Elapsed >= DreySpring::Takeoff && Move.SpringLanded == 0.f;
        const auto Response = bRunningCharge || bRush || bPouncing || Move.bDisengaging ? ECR_Ignore : ECR_Block;
        if (GetCapsuleComponent()->GetCollisionResponseToChannel(ECC_Pawn) != Response)
        {
            GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, Response);
        }
    }
    // Keep the shared audio clock continuous while the charge switches to a running pose.
    float ClipTime = Elapsed;
    float CueTime = Elapsed;
    if (bVault)
    {
        // Compress continuously during both cries. Start the landing pose and thud on
        // replicated contact, including when a ledge shortens or extends the flight.
        constexpr float Approach = .08f;
        if (Move.SpringLanded > 0.f)
        {
            CueTime = DreySpring::Landing + FMath::Max(0.f, Elapsed - Move.SpringLanded);
        }
        else if (Elapsed > DreySpring::Landing - Approach)
        {
            const float Remaining = Approach * FMath::Exp((DreySpring::Landing - Approach - Elapsed) / Approach);
            CueTime = DreySpring::Landing - FMath::Max(.001f, Remaining);
        }
        constexpr float ClipTakeoff = .45f;
        ClipTime = CueTime < DreySpring::Takeoff ? ClipTakeoff * CueTime / DreySpring::Takeoff
            : ClipTakeoff + (CueTime - DreySpring::Takeoff);
    }
    else if (bRunningCharge)
    {
        ClipTime = (Elapsed - ChargeStart) * 2.25f;
    }
    Visual->UpdatePose(Kind, Move.bActing && !bRunningCharge, ClipTime);
    Visual->ApplyWound(Wound);
    DreyAudio::UpdateHeavy(this, Kind, Move.bActing, CueTime);
    if (Kind == EDreyHeavyKind::Gallnut)
    {
        const float T = (Elapsed - SpitTime) / (Profile(Kind).StrikeTime - SpitTime);
        const bool bFlying = Move.bActing && T >= 0 && T < 1;
        Glob->SetVisibility(bFlying);
        if (GlobLight) GlobLight->SetVisibility(bFlying);
        if (Spray) Spray->SetVisibility(bFlying);
        if (bFlying && Spray)
        {
            const FVector Start = HeadLocation();
            const FVector Direction = FVector(Move.Focus) - Start + FVector(0,0,650 * (1 - 2 * T));
            Glob->SetWorldLocationAndRotation(SpitArc(Start, Move.Focus, T), Direction.Rotation());
            const FVector Side = FVector::CrossProduct(FVector::UpVector, Direction).GetSafeNormal();
            const int32 Count = Spray->GetInstanceCount();
            for (int32 I = 0; I < Count; ++I)
            {
                const float Lag = (I + 1) * .012f;
                const FVector At = SpitArc(Start, Move.Focus, FMath::Max(0.f, T - Lag))
                    + Side * (FMath::Sin(4.f * I) * I * 3) - FVector(0,0,I * I * .7);
                const float Scale = T < Lag ? 0.f : .18f - .019f * I;
                Spray->UpdateInstanceTransform(I, FTransform(Direction.Rotation(), At,
                    FVector(1.45,1,1) * Scale), true, I == Count - 1, true);
            }
        }
    }
}

FVector ADreyHeavy::HeadLocation() const
{
    return Visual->GetHeadLocation();
}

void ADreyHeavy::HitByPlayer(ADreyCharacter& Player, bool bHeadshot, int32 Damage, FVector ImpactPoint, FVector Direction)
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!HasAuthority() || !Game || Game->Finished() || Health <= 0 || Damage <= 0 || IsRetreating())
    {
        return;
    }
    const bool bQueen = Kind == EDreyHeavyKind::Matriarch;
    const int32 RetreatHealth = bQueen ? MaxHealth * RetreatPercent / 100 : 0;
    const int32 Applied = FMath::Min(Health - RetreatHealth, Damage);
    Health -= Applied;
    Wound.Record(*this, ImpactPoint, Direction, float(Health) / MaxHealth);
    ForceNetUpdate();
    if (auto* Stats = Player.GetPlayerState<ADreyPlayerState>())
    {
        // The boss has her own damage category and a shared bonus. Exclude overkill.
        if (Kind == EDreyHeavyKind::Matriarch)
        {
            Stats->MatriarchDamage += Applied;
        }
        else if (Health == 0)
        {
            ++Stats->SpecialKills;
        }
        if (Health == 0)
        {
            ++Stats->Kills;
        }
    }
    if (bQueen && Health == RetreatHealth)
    {
        EndCharge();
        Target.Reset();
        Move = {};
        Move.Started = Game->GetServerWorldTimeSeconds();
        Move.bDisengaging = true;
        const FVector Centre = Game->LocationOf(EDreyGoal::Shuttle);
        const FVector Offset = GetActorLocation() - Centre;
        const FVector Exit = FMath::Abs(Offset.X) > FMath::Abs(Offset.Y)
            ? FVector(FMath::Sign(Offset.X), 0, 0) : FVector(0, Offset.Y < 0 ? -1 : 1, 0);
        Move.Focus = Centre + Exit * 3400;
        NextPath = 0;
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
        GetCharacterMovement()->bOrientRotationToMovement = true;
        GetCharacterMovement()->MaxWalkSpeed = 950.f;
        SetLifeSpan(8.f); // Fallback if scenery traps her before the tree line.
        Game->UpdateBonus(EDreyBonus::Complete);
        if (Encounters.IsValid()) Encounters->CoverRetreat();
        UE_LOG(LogTemp, Display, TEXT("Drey Matriarch retreat hp=%d/%d from=%s exit=%s"),
            Health, MaxHealth, *GetActorLocation().ToString(), *Move.Focus.ToString());
    }
    else if (Health <= 0)
    {
        Game->PlayCreatureDeath(bHeadshot ? HeadLocation() : GetActorLocation(), bHeadshot, Kind == EDreyHeavyKind::Gallnut);
        UE_LOG(LogTemp, Display, TEXT("Drey heavy %s killed head=%d"), *UEnum::GetValueAsString(Kind), bHeadshot);
        LeaveBody(Wound);
        Destroy();
    }
}

void ADreyHeavy::LeaveBody_Implementation(FDreyWound FinalWound)
{
    if (GetNetMode() != NM_DedicatedServer)
    {
        DreyAudio::PlayDeathCall(this);
        Visual->LeaveBody(FinalWound);
    }
}
