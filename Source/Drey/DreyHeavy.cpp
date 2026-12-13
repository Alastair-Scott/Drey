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
    // Prepend a still warning to the authored Vault clip. Audio uses the full action clock.
    constexpr float SpringheelWarning = .40f;
    constexpr float TakeoffTime = SpringheelWarning + .45f;
    constexpr float LandingTime = SpringheelWarning + 1.21f;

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
            { 34, 41, 440, 120, 1000, LandingTime, SpringheelWarning + 1.74f, 1.0f, 185, 25 },
            { 65, 78, 200, 360,  1500, ChargeStart, ChargeEnd, 1.4f, 0, 30 },
            { 24, 43, 335, 180, 3200, 1.79f, 1.92f, 1.6f, 200, 15 },
            {140,187, 310, 1400,  520, DreyQueen::SwipeHit, DreyQueen::SwipeEnd, 1.0f, 600, 35 }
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
    GetCharacterMovement()->GravityScale = Kind == EDreyHeavyKind::Springheel ? 2.4f : 1.f;
    GetCharacterMovement()->MaxStepHeight = FMath::Min(44.f, Body.RigHalfHeight * Scale * 0.65f);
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
    Enemy->Health = Body.Health;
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
        Enemy->Encounters = &Director;
        if (auto* Game = World->GetGameState<ADreyGameState>())
        {
            Enemy->Health += 1100 * FMath::Max(0, World->GetNumPlayerControllers() - 1);
            Game->MatriarchHealthAtSpawn = Enemy->Health;
            Game->UpdateBonus(EDreyBonus::Active);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("Drey heavy %s spawned %s"), *UEnum::GetValueAsString(Species), *Enemy->GetActorLocation().ToString());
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

        // Give a Springheel a bounded lateral approach, even if it spawns within pounce range.
        if (bSpring && Range < 1650 && FlankUntil == 0)
        {
            FlankUntil = Now + 1.2;
            FlankSign = FMath::RandBool() ? 1.f : -1.f;
        }
        const bool bFlanking = bSpring && Now < FlankUntil && Range > 350;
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
        if (bFlanking || (bSpit && bInRange))
        {
            // Gallnuts back out even when the shot is ready. With a blocked arc,
            // move across the lane for a new angle instead of chasing the target.
            const FVector Side(-Forward.Y, Forward.X, 0);
            auto* Nav = UNavigationSystemV1::GetCurrent(GetWorld());
            FNavLocation Projected;
            bool bFound = false;
            const FVector Here = Feet - Delta;
            const FVector Centre = bFlanking ? Feet - Forward * 380 :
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
        const float StandOff = bQueen ? 205.f : 30.f; // Added to the capsule radius.
        bSteer = !AI || AI->MoveToLocation(SteerGoal, StandOff, true, true, true, false) == EPathFollowingRequestResult::Failed;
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
    Motion->Force = ChargeDirection * ChargeSpeed;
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

// Follow actual swept movement, including on a slow frame. Never steer after the warning.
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
        if (Elapsed < (bQueen ? DreyQueen::ChargeStart : ChargeStart))
        {
            return true;
        }
        if (Remaining <= 0 || !GetCharacterMovement()->IsMovingOnGround())
        {
            return false;
        }
        bLaunched = true;
        bChargeBlocked = false;
        ChargeDirection = GetActorForwardVector().GetSafeNormal2D();
        LastChargeLocation = GetActorLocation();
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
    // Her lowered shoulders and forearms lead the body. Extend along the locked
    // heading only, preserving the lateral dodge window and testing cover from the body.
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
    return !bChargeBlocked && Remaining > 0 && Target.IsValid() && Target->IsAlive() &&
        GetCharacterMovement()->GetRootMotionSourceByID(ChargeMotion).IsValid();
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
    UE_LOG(LogTemp, Verbose, TEXT("%s stop %s blocked=%d elapsed=%.3f"),
        *UEnum::GetValueAsString(Kind),
        *GetName(), bChargeBlocked, GetWorld()->GetTimeSeconds() - Move.Started);
    Carried.Reset();
    Touched.Reset();
}

void ADreyHeavy::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    EndCharge();
    Super::EndPlay(EndPlayReason);
}

void ADreyHeavy::Pounce()
{
    // Commit to the position seen at the warning. Leave room for the two capsules at touchdown.
    const auto* Movement = GetCharacterMovement();
    const FVector Delta = FVector(Move.Focus) - Movement->GetActorFeetLocation();
    constexpr float FlightTime = LandingTime - TakeoffTime;
    const double Travel = FMath::Max(0.0, Delta.Size2D() - 95.0);
    FVector LaunchVelocity = Delta.GetSafeNormal2D() * (Travel / FlightTime);
    LaunchVelocity.Z = Delta.Z / FlightTime - .5f * Movement->GetGravityZ() * FlightTime;
    LaunchCharacter(LaunchVelocity, true, true);
    ForceNetUpdate();
    UE_LOG(LogTemp, Verbose, TEXT("Springheel launch %s from=%s velocity=%s t=%.3f"),
        *GetName(), *GetActorLocation().ToString(), *LaunchVelocity.ToString(), GetWorld()->GetTimeSeconds());
}

void ADreyHeavy::ReleaseBrood(float Elapsed)
{
    auto* Director = Encounters.Get();
    if (!Director)
    {
        return;
    }
    // Consume each slot once even if a landing is blocked or a frame spans two launches.
    while (BroodIndex < BroodCount && Elapsed >= DreyQueen::BroodStart + BroodIndex * DreyQueen::BroodInterval)
    {
        Director->SpitNibbler(*this, Visual->GetMouthLocation(), Move.Focus, BroodIndex, BroodCount);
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
    }
    else if (Move.QueenAction == EQueen::Brood)
    {
        ReleaseBrood(Elapsed);
        if (Elapsed < DreyQueen::BroodEnd)
        {
            return;
        }
    }
    else if (bSpringheel && !bLaunched && Elapsed >= TakeoffTime)
    {
        bLaunched = true;
        Pounce();
        return;
    }
    else if (!bStruck && Elapsed >= Body.StrikeTime && (!bSpringheel || GetCharacterMovement()->IsMovingOnGround()))
    {
        if (bSpringheel)
        {
            GetCharacterMovement()->StopMovementImmediately();
            UE_LOG(LogTemp, Verbose, TEXT("Springheel landed %s at=%s elapsed=%.3f"),
                *GetName(), *GetActorLocation().ToString(), Elapsed);
        }
        bStruck = true;
        Impact();
    }
    if (bCharging || Elapsed >= Body.Duration)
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
            if (Kind == EDreyHeavyKind::Bulwark || Kind == EDreyHeavyKind::Matriarch)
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
        if (Move.bActing)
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
    if (!HasAuthority() && (Kind == EDreyHeavyKind::Bulwark || Kind == EDreyHeavyKind::Matriarch))
    {
        const bool bRush = Move.QueenAction == EQueen::Charge &&
            Elapsed >= DreyQueen::ChargeStart && Elapsed < DreyQueen::ChargeEnd;
        const auto Response = bRunningCharge || bRush ? ECR_Ignore : ECR_Block;
        if (GetCapsuleComponent()->GetCollisionResponseToChannel(ECC_Pawn) != Response)
        {
            GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, Response);
        }
    }
    // Keep the shared audio clock continuous while the charge switches to a running pose.
    float ClipTime = Elapsed;
    if (Move.bActing && Kind == EDreyHeavyKind::Springheel)
    {
        ClipTime = FMath::Max(0.f, Elapsed - SpringheelWarning);
    }
    else if (bRunningCharge)
    {
        ClipTime = (Elapsed - ChargeStart) * 2.25f;
    }
    Visual->UpdatePose(Kind, Move.bActing && !bRunningCharge, ClipTime);
    DreyAudio::UpdateHeavy(this, Kind, Move.bActing, Elapsed);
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

void ADreyHeavy::HitByPlayer(ADreyCharacter& Player, bool bHeadshot, int32 Damage)
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!HasAuthority() || !Game || Game->Finished() || Health <= 0 || Damage <= 0)
    {
        return;
    }
    const int32 Applied = FMath::Min(Health, Damage);
    Health -= Applied;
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
    if (Health <= 0)
    {
        if (Kind == EDreyHeavyKind::Matriarch)
        {
            Game->UpdateBonus(EDreyBonus::Complete);
        }
        Game->PlayCreatureDeath(bHeadshot ? HeadLocation() : GetActorLocation(), bHeadshot, Kind == EDreyHeavyKind::Gallnut);
        UE_LOG(LogTemp, Display, TEXT("Drey heavy %s killed head=%d"), *UEnum::GetValueAsString(Kind), bHeadshot);
        LeaveBody();
        Destroy();
    }
}

void ADreyHeavy::LeaveBody_Implementation()
{
    if (GetNetMode() != NM_DedicatedServer) Visual->LeaveBody();
}
