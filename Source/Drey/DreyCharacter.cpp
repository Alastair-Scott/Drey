#include "DreyCharacter.h"
#include "DreySettings.h"

#include "Audio/DreyAudio.h"
#include "DreyGameState.h"
#include "Orbital/DreyCrewComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "NiagaraSystem.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/RootMotionSource.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace
{
    constexpr float WalkSpeed = 500.f;
    constexpr float SprintSpeed = 800.f;
    constexpr float RollDuration = .50f;
    constexpr float DodgeDuration = .24f;
    constexpr float RollCooldown = 1.1f;
}

float UDreyCharacterMovement::GetMaxSpeed() const
{
    // Use the current move on both the predicting client and the host. Keep strafe sprint.
    const float Speed = Super::GetMaxSpeed();
    if (Speed > WalkSpeed && CharacterOwner &&
        FVector::DotProduct(Acceleration, CharacterOwner->GetActorForwardVector()) < -1.)
        return WalkSpeed;
    return Speed;
}

ADreyCharacter::ADreyCharacter(const FObjectInitializer& Initializer)
    : Super(Initializer.SetDefaultSubobjectClass<UDreyCharacterMovement>(CharacterMovementComponentName))
{
    bAlwaysRelevant = true; // All four suits are potential spectator cameras and revive targets.
    GetCapsuleComponent()->InitCapsuleSize(42.f, 96.f);
    bUseControllerRotationYaw = true;
    GetCharacterMovement()->MaxWalkSpeed = WalkSpeed;
    GetCharacterMovement()->JumpZVelocity = 450.f;
    GetCharacterMovement()->AirControl = 0.3f;

    Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
    Arm->SetupAttachment(GetRootComponent());
    Arm->bUsePawnControlRotation = true;
    Arm->TargetArmLength = 260.f;
    Arm->TargetOffset = FVector(0, 0, 66);
    Arm->SocketOffset = FVector(0, 60, 12);

    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
    Camera->SetupAttachment(Arm, USpringArmComponent::SocketName);
    Camera->FieldOfView = 85.f;

    Torch = CreateDefaultSubobject<USpotLightComponent>(TEXT("SuitTorch"));
    Torch->SetupAttachment(GetRootComponent());
    Torch->SetRelativeLocation(FVector(32, 27, 65));
    Torch->SetMobility(EComponentMobility::Movable);
    // Give the beam a soft range limit. It must reach the 28 m turn without
    // blowing out nearby faces or the reflective metal in Station 09.
    Torch->SetUseInverseSquaredFalloff(false);
    Torch->SetIntensityUnits(ELightUnits::Unitless);
    Torch->SetIntensity(15.f);
    Torch->SetLightFalloffExponent(1.55f);
    Torch->SetAttenuationRadius(3850.f);
    Torch->SetInnerConeAngle(6.f);
    Torch->SetOuterConeAngle(18.f);
    Torch->SetSourceRadius(5.f);
    Torch->SetSoftSourceRadius(20.f);
    Torch->SetSpecularScale(.12f);
    Torch->SetVolumetricScatteringIntensity(.018f);
    Torch->SetCastShadows(false);
    Torch->SetLightColor(FLinearColor(.94f, .975f, 1.f));

    auto* Rim = CreateDefaultSubobject<UPointLightComponent>(TEXT("SuitRim"));
    Rim->SetupAttachment(GetRootComponent());
    Rim->SetRelativeLocation(FVector(-53, -70, 114));
    Rim->SetIntensityUnits(ELightUnits::Candelas);
    Rim->SetIntensity(3.8f);
    Rim->SetAttenuationRadius(195.f);
    Rim->SetSourceRadius(22.f);
    Rim->SetCastShadows(false);
    Rim->SetVolumetricScatteringIntensity(0.f);
    Rim->SetLightColor(FLinearColor(.34f, .62f, 1.f));

    Crew = CreateDefaultSubobject<UDreyCrewComponent>(TEXT("Crew"));
    FlashLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("SuitFlash"));
    FlashLight->SetupAttachment(GetRootComponent());
    FlashLight->SetIntensityUnits(ELightUnits::Candelas);
    FlashLight->SetAttenuationRadius(550);
    FlashLight->SetCastShadows(false);
    FlashLight->SetVolumetricScatteringIntensity(.055f);
    FlashLight->SetVisibility(false);
}

void ADreyCharacter::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode() == NM_DedicatedServer) return;
    if (!IsAlive()) SetDowned(true);

    // WindForce needs ChaosNiagara, which registers after the character defaults load.
    Flashes = {
        LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NW_MuzzleFX/Particle_FX/FXS_NS_MuzzleFlash_04.FXS_NS_MuzzleFlash_04")),
        LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NW_MuzzleFX/Particle_FX/FXS_NS_MuzzleFlash_05.FXS_NS_MuzzleFlash_05")),
        LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NW_MuzzleFX/Particle_FX/FXS_NS_MuzzleFlash_06.FXS_NS_MuzzleFlash_06")),
        LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NW_MuzzleFX/Particle_FX/FXS_NS_MuzzleFlash_08.FXS_NS_MuzzleFlash_08"))
    };
    Tracer = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NiagaraExamples/FX_Weapons/Trails/NS_BulletTracer.NS_BulletTracer"));
    MetalImpact = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NiagaraExamples/FX_Weapons/Impacts/NS_Impact_Metal.NS_Impact_Metal"));
    WoodImpact = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NiagaraExamples/FX_Weapons/Impacts/NS_Impact_Wood.NS_Impact_Wood"));
    StoneImpact = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/NiagaraExamples/FX_Weapons/Impacts/NS_Impact_Concrete.NS_Impact_Concrete"));

    // UE defers compilation of older Niagara assets until first use in editor games.
    auto Prepare = [](UNiagaraSystem* System)
    {
        if (!System) return;
        System->EnsureFullyLoaded();
#if WITH_EDITOR
        if (System->NeedsRequestCompile()) System->RequestCompile(false);
#endif
    };
    for (UNiagaraSystem* System : Flashes) Prepare(System);
    Prepare(Tracer);
    Prepare(MetalImpact);
    Prepare(WoodImpact);
    Prepare(StoneImpact);
}

void ADreyCharacter::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (HasAuthority() && (Health < 100 || ReviveEnds > 0)) UpdateRecovery();
    if (HasAuthority() && (bTriggerHeld || BurstLeft || bScoutQueued || ReloadEndAt > 0)) UpdateFire();
    if (GetNetMode() == NM_DedicatedServer)
    {
        return;
    }
    Crew->SetReloadProgress(ReloadProgress());
    UpdateFlash();
    const bool bLit = bTorchEnabled && IsAlive();
    if (Torch->IsVisible() != bLit)
    {
        Torch->SetVisibility(bLit);
    }
    if (bLit)
    {
        // Remote view pitch already travels with character movement.
        FRotator Aim = Controller ? GetControlRotation() : GetBaseAimRotation();
        Aim.Pitch -= 2.5;
        Torch->SetWorldRotation(Aim);
    }
}

void ADreyCharacter::ServerToggleTorch_Implementation()
{
    if (IsAlive())
    {
        bTorchEnabled = !bTorchEnabled;
        UE_LOG(LogTemp, Verbose, TEXT("Drey torch %s enabled=%d"), *GetName(), bTorchEnabled);
        ForceNetUpdate();
    }
}

void ADreyCharacter::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
    Super::CalcCamera(DeltaTime, OutResult);
    const auto& Prefs = GetWorld()->GetSubsystem<UDreySettings>()->Get();
    FocusBlend = FMath::FInterpTo(FocusBlend, bFocused ? 1.f : 0.f, DeltaTime, 17.f);
    OutResult.FOV = FMath::Lerp(float(Prefs.FieldOfView), 44.f, FocusBlend);
    const float Age = GetWorld()->GetTimeSeconds() - FMath::Max(LastShot, LastPredictedShot);
    if (Age < .22f && Prefs.Shake > 0)
    {
        // Push the view back along the aim axis. Never steer the reticle for the player.
        const auto Kit = GetLoadout();
        const float Power = Kit == EDreyLoadout::Scout ? 2.7f : Kit == EDreyLoadout::Heavy ? 1.25f : 1.f;
        const float Kick = (1.f - FMath::SmoothStep(0.f, .22f, Age)) * Power * Prefs.Shake * .01f;
        OutResult.FOV += Kick * 2.1f;
        OutResult.Rotation.Roll += Kick * .6f * FMath::Cos(Age * 46.f);
    }
    const double HurtTime = GetWorld()->GetTimeSeconds() - LastHurt;
    if (HurtTime >= 0. && HurtTime < .24)
    {
        OutResult.Rotation.Roll += FMath::Sin(HurtTime * 52.) * (1. - HurtTime / .24) * Prefs.Shake * .03;
    }
    if (!Prefs.bBlur)
    {
        OutResult.PostProcessSettings.bOverride_MotionBlurAmount = true;
        OutResult.PostProcessSettings.MotionBlurAmount = 0.f;
    }
    const float Left = float(RollEnds - GetWorld()->GetTimeSeconds());
    if (Left > 0.f)
    {
        // Keep the tucked body in frame, then restore the current focus without moving aim.
        const float Weight = FMath::SmoothStep(0.f, .16f, FMath::Min(Left, RollDuration - Left));
        OutResult.FOV = FMath::Lerp(OutResult.FOV, Prefs.FieldOfView + 16.f, Weight);
        OutResult.PostProcessSettings.bOverride_MotionBlurAmount = true;
        OutResult.PostProcessSettings.MotionBlurAmount = Prefs.bBlur ? .06f : 0.f;
    }
}

void ADreyCharacter::PawnClientRestart()
{
    Super::PawnClientRestart();
    if (auto* PC = Cast<APlayerController>(GetController()); PC && PC->IsLocalController())
    {
        GetWorld()->GetSubsystem<UDreySettings>()->ApplyKeys(PC);
        if (UDreySettings::IsOpen(PC)) return;
        PC->SetShowMouseCursor(false);
        PC->SetInputMode(FInputModeGameOnly());
        UE_LOG(LogTemp, Display, TEXT("Drey: local character ready at %s"), *GetActorLocation().ToString());
    }
}

void ADreyCharacter::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindAxis(TEXT("MoveForward"), this, &ADreyCharacter::MoveForward);
    Input->BindAxis(TEXT("MoveRight"), this, &ADreyCharacter::MoveRight);
    Input->BindAxis(TEXT("Turn"), this, &ADreyCharacter::Turn);
    Input->BindAxis(TEXT("LookUp"), this, &ADreyCharacter::LookUp);
    Input->BindKey(EKeys::Escape, IE_Pressed, this, &ADreyCharacter::OpenSettings);
    Input->BindAction(TEXT("Reload"), IE_Pressed, this, &ADreyCharacter::ServerReload);
    Input->BindAction(TEXT("Medkit"), IE_Pressed, this, &ADreyCharacter::ServerMedkit);
    Input->BindAction(TEXT("Kick"), IE_Pressed, this, &ADreyCharacter::ServerKick);
    Input->BindAction(TEXT("Torch"), IE_Pressed, this, &ADreyCharacter::ServerToggleTorch);
    Input->BindAction(TEXT("Interact"), IE_Pressed, this, &ADreyCharacter::InteractPressed);
    Input->BindAction(TEXT("Interact"), IE_Released, this, &ADreyCharacter::InteractReleased);
    Input->BindAction(TEXT("Focus"), IE_Pressed, this, &ADreyCharacter::Focus);
    Input->BindAction(TEXT("Focus"), IE_Released, this, &ADreyCharacter::ReleaseFocus);
    Input->BindAction(TEXT("Fire"), IE_Pressed, this, &ADreyCharacter::StartFire);
    Input->BindAction(TEXT("Fire"), IE_Released, this, &ADreyCharacter::StopFire);
    Input->BindAction(TEXT("Sprint"), IE_Pressed, this, &ADreyCharacter::StartSprint);
    Input->BindAction(TEXT("Sprint"), IE_Released, this, &ADreyCharacter::ReleaseSprint);
    Input->BindAction(TEXT("Roll"), IE_Pressed, this, &ADreyCharacter::Roll);
    Input->BindAction(TEXT("Jump"), IE_Pressed, this, &ACharacter::Jump);
    Input->BindAction(TEXT("Jump"), IE_Released, this, &ACharacter::StopJumping);
}

void ADreyCharacter::OpenSettings()
{
    auto* PC = Cast<APlayerController>(Controller);
    if (!PC || !PC->IsLocalController() || UDreySettings::IsOpen(PC)) return;
    StopFire();
    InteractReleased();
    StopSprint();
    StopJumping();
    ReleaseFocus();
    UDreySettings::Open(PC);
}

float ADreyCharacter::LookSpeed() const
{
    const auto& Prefs = GetWorld()->GetSubsystem<UDreySettings>()->Get();
    return Prefs.Sensitivity * .01f * (bFocused ? Prefs.FocusSensitivity * .01f : 1.f);
}

void ADreyCharacter::Turn(float Value)
{
    const auto& Prefs = GetWorld()->GetSubsystem<UDreySettings>()->Get();
    AddControllerYawInput((Prefs.bInvertX ? -Value : Value) * LookSpeed());
}

void ADreyCharacter::LookUp(float Value)
{
    const auto& Prefs = GetWorld()->GetSubsystem<UDreySettings>()->Get();
    AddControllerPitchInput((Prefs.bInvertY ? -Value : Value) * LookSpeed());
}

void ADreyCharacter::MoveForward(float Value)
{
    AddMovementInput(GetActorForwardVector(), Value);
}

void ADreyCharacter::MoveRight(float Value)
{
    AddMovementInput(GetActorRightVector(), Value);
}

void ADreyCharacter::StartSprint()
{
    const auto& Prefs = GetWorld()->GetSubsystem<UDreySettings>()->Get();
    SetSprint(!Prefs.bToggleSprint || GetCharacterMovement()->MaxWalkSpeed < SprintSpeed);
}

void ADreyCharacter::ReleaseSprint()
{
    if (!GetWorld()->GetSubsystem<UDreySettings>()->Get().bToggleSprint) StopSprint();
}

void ADreyCharacter::StopSprint()
{
    SetSprint(false);
}

void ADreyCharacter::SetSprint(bool bHeld)
{
    GetCharacterMovement()->MaxWalkSpeed = bHeld && IsAlive() ? SprintSpeed : WalkSpeed;
    if (!HasAuthority() && IsLocallyControlled())
    {
        ServerSprint(bHeld);
    }
}

void ADreyCharacter::ServerSprint_Implementation(bool bHeld)
{
    SetSprint(bHeld);
}

bool ADreyCharacter::CanJumpInternal_Implementation() const
{
    return GetWorld()->GetTimeSeconds() >= RollEnds && Super::CanJumpInternal_Implementation();
}

void ADreyCharacter::Roll()
{
    if (!IsAlive() || !GetCharacterMovement()->IsMovingOnGround() || GetWorld()->GetTimeSeconds() < NextRoll)
    {
        return;
    }
    const FVector Direction = GetLastMovementInputVector().GetSafeNormal2D();
    ServerRoll(Direction.IsNearlyZero() ? GetActorForwardVector() : Direction);
}

void ADreyCharacter::ServerRoll_Implementation(FVector_NetQuantizeNormal Direction)
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    const double Now = GetWorld()->GetTimeSeconds();
    if (!Game || Game->Finished() || !Controller || !IsAlive() || Now < NextRoll ||
        !GetCharacterMovement()->IsMovingOnGround() || Direction.ContainsNaN() || Direction.SizeSquared2D() < .5)
    {
        return;
    }
    GetWorldTimerManager().ClearTimer(KickContact);
    CancelRevive();
    CancelReload();
    bScoutQueued = false;
    DodgeUntil = Now + DodgeDuration;
    BeginRoll(Direction.GetSafeNormal2D());
}

void ADreyCharacter::BeginRoll_Implementation(FVector_NetQuantizeNormal Direction)
{
    const double Now = GetWorld()->GetTimeSeconds();
    RollEnds = Now + RollDuration;
    NextRoll = Now + RollCooldown;
    // CharacterMovement sweeps the capsule and replicates the result to simulated proxies.
    if (HasAuthority() || IsLocallyControlled())
    {
        StopJumping();
        auto Motion = MakeShared<FRootMotionSource_ConstantForce>();
        Motion->InstanceName = TEXT("DreyRoll");
        Motion->AccumulateMode = ERootMotionAccumulateMode::Override;
        Motion->Priority = 5;
        Motion->Force = Direction * 950.f;
        Motion->Duration = RollDuration;
        Motion->Settings.SetFlag(ERootMotionSourceSettingsFlags::IgnoreZAccumulate);
        Motion->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::ClampVelocity;
        Motion->FinishVelocityParams.ClampVelocity = GetCharacterMovement()->MaxWalkSpeed;
        GetCharacterMovement()->ApplyRootMotionSource(Motion);
    }
    if (GetNetMode() != NM_DedicatedServer)
    {
        Crew->PlayRoll(Direction, RollDuration);
        DreyAudio::PlayRoll(GetWorld(), GetActorLocation());
    }
    UE_LOG(LogTemp, Verbose, TEXT("Drey roll %s at %.3f dir=%s"), *GetName(), Now, *Direction.ToString());
}

void ADreyCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADreyCharacter, Health);
    DOREPLIFETIME(ADreyCharacter, ReviveTarget);
    DOREPLIFETIME(ADreyCharacter, ReviveEnds);
    DOREPLIFETIME(ADreyCharacter, ReloadEndAt);
    DOREPLIFETIME(ADreyCharacter, ReloadDuration);
    DOREPLIFETIME_CONDITION(ADreyCharacter, Spent, COND_OwnerOnly);
    DOREPLIFETIME_CONDITION(ADreyCharacter, MedkitReadyAt, COND_OwnerOnly);
    DOREPLIFETIME(ADreyCharacter, bTorchEnabled);
}

void ADreyCharacter::UnPossessed()
{
    ResetFire();
    CancelRevive();
    Super::UnPossessed();
    if (auto* Game = GetWorld()->GetGameState<ADreyGameState>(); Game && !GetWorld()->bIsTearingDown)
    {
        Game->DropCore(this);
        Game->CheckCrew();
    }
}

bool ADreyCharacter::IsDodging() const
{
    return GetWorld()->GetTimeSeconds() < DodgeUntil;
}

bool ADreyCharacter::CanBeHit(bool bCarriedImpact) const
{
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    return HasAuthority() && CanBeDamaged() && IsAlive() && Game && !Game->Finished() &&
        !IsDodging() && (bCarriedImpact || GetWorld()->GetTimeSeconds() >= ProtectedUntil);
}

void ADreyCharacter::Hurt(int32 Damage, bool bCarriedImpact)
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    // A wall impact continues an admitted charge even during its contact protection.
    if (Damage <= 0 || !CanBeHit(bCarriedImpact)) return;
    const int32 Previous = Health;
    Health = FMath::Max(0, Health - Damage);
    ProtectedUntil = GetWorld()->GetTimeSeconds() + 0.6;
    NextRegen = GetWorld()->GetTimeSeconds() + 10.;
    OnRep_Health(Previous);
    ForceNetUpdate();
    if (!IsAlive())
    {
        Game->DropCore(this);
        Game->CheckCrew();
    }
}

void ADreyCharacter::OnRep_Health(int32 Previous)
{
    if (Health < Previous)
    {
        LastHurt = GetWorld()->GetTimeSeconds();
        if (IsLocallyControlled()) DreyAudio::PlayHurt(GetWorld());
    }
    if (IsAlive() != (Previous > 0)) SetDowned(!IsAlive());
}

void ADreyCharacter::ScheduleCheckpoint()
{
    if (!GetWorldTimerManager().IsTimerActive(RespawnTimer))
        GetWorldTimerManager().SetTimer(RespawnTimer, this, &ADreyCharacter::Respawn, 3.f);
}

void ADreyCharacter::Respawn()
{
    auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished() || !Controller || IsAlive())
    {
        return;
    }
    const FVector Checkpoint = Game->Checkpoint();
    bool bPlaced = false;
    if (!Checkpoint.IsZero())
    {
        for (int Offset : {0, 150, -150, 300, -300})
        {
            if (TeleportTo(Checkpoint + FVector(0, Offset, 0), FRotator::ZeroRotator))
            {
                bPlaced = true;
                break;
            }
        }
    }
    if (!bPlaced)
    {
        AActor* Start = GetWorld()->GetAuthGameMode()->ChoosePlayerStart(Controller);
        bPlaced = Start && TeleportTo(Start->GetActorLocation(), Start->GetActorRotation());
    }
    if (!bPlaced)
    {
        GetWorldTimerManager().SetTimer(RespawnTimer, this, &ADreyCharacter::Respawn, 1.f);
        return;
    }
    Controller->ClientSetRotation(GetActorRotation(), true);
    Spent = 0;
    StandUp(100);
}

void ADreyCharacter::Focus()
{
    if (!IsAlive())
    {
        ServerCycleCamera(false);
        return;
    }
    Crew->SetFocused(true);
    bFocused = true;
    if (!HasAuthority()) ServerFocus(true);
}

void ADreyCharacter::ReleaseFocus()
{
    Crew->SetFocused(false);
    bFocused = false;
    if (!HasAuthority() && IsLocallyControlled()) ServerFocus(false);
}

void ADreyCharacter::ServerFocus_Implementation(bool bHeld)
{
    bFocused = bHeld && IsAlive();
    Crew->SetFocused(bFocused);
}

float ADreyCharacter::SpreadDegrees() const
{
    // Backpedalling and holding sprint at a standstill still count as walking.
    const float Sprint = FMath::Clamp((float(GetVelocity().Size2D()) - WalkSpeed) / (SprintSpeed - WalkSpeed), 0.f, 1.f);
    return .12f + (bFocused ? 0.f : .70f) + Sprint * .65f;
}
