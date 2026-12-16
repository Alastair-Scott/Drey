#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "DreyLoadout.h"
#include "DreyCharacter.generated.h"

UCLASS()
class UDreyCharacterMovement : public UCharacterMovementComponent
{
    GENERATED_BODY()

public:
    virtual float GetMaxSpeed() const override;
};

UENUM()
enum class EDreyPain : uint8 { Silent, Nibbler, Heavy };

UCLASS()
class DREY_API ADreyCharacter : public ACharacter
{
    GENERATED_BODY()

public:
    ADreyCharacter(const FObjectInitializer& Initializer);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
    virtual void PawnClientRestart() override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    bool IsAlive() const { return Health > 0; }
    bool IsTorchOn() const { return bTorchEnabled; }
    int32 GetHealth() const { return Health; }
    void Hurt(int32 Damage, bool bCarriedImpact = false);
    bool CanBeHit(bool bCarriedImpact = false) const;
    bool IsDodging() const;
    ADreyCharacter* ReviveCandidate() const;
    ADreyCharacter* Reviving() const { return ReviveTarget; }
    float ReviveProgress() const;
    void ScheduleCheckpoint();

    EDreyLoadout GetLoadout() const;
    int32 Ammo() const { return DreyKit::Magazine(GetLoadout()).Capacity - Spent; }
    float ReloadProgress() const;
    float SpreadDegrees() const;
    double MedkitRemaining() const;
    ADreyCharacter* HealTarget() const;
    double LastHeal = -1;
    double LastShot = -1;
    bool bCriticalHit = false;
    virtual void UnPossessed() override;
    double LastHit = -1;
    double LastHurt = -1;

protected:
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
    UPROPERTY(ReplicatedUsing=OnRep_Health)
    int32 Health = 100;

    UFUNCTION()
    void OnRep_Health(int32 Previous);

    UPROPERTY(Replicated)
    double MedkitReadyAt = 0;

    UFUNCTION(Server, Reliable)
    void ServerMedkit();

    UFUNCTION(NetMulticast, Unreliable)
    void ShowHeal();

    UFUNCTION(Server, Reliable)
    void ServerInteract(bool bPressed);

    UFUNCTION(Server, Reliable)
    void ServerCycleCamera(bool bNext);

    UPROPERTY(Replicated)
    TObjectPtr<ADreyCharacter> ReviveTarget;

    UPROPERTY(Replicated)
    double ReviveEnds = 0;

    void InteractPressed();
    void InteractReleased();
    bool CanRevive(const ADreyCharacter* Other) const;
    void CancelRevive();
    void UpdateRecovery();
    void SetDowned(bool bDown);
    void StandUp(int32 RestoredHealth);
    void CycleCamera(bool bNext);
    double NextRegen = 0;

    UPROPERTY()
    TObjectPtr<class USpotLightComponent> Torch;

    UPROPERTY(Replicated)
    bool bTorchEnabled = true;

    UFUNCTION(Server, Reliable)
    void ServerToggleTorch();

    void Respawn();
    void OpenSettings();
    void Turn(float Value);
    void LookUp(float Value);
    float LookSpeed() const;
    bool bFocused = false;
    void MoveForward(float Value);
    void MoveRight(float Value);
    void StartSprint();
    void ReleaseSprint();
    void StopSprint();
    void SetSprint(bool bHeld);
    void Roll();
    virtual bool CanJumpInternal_Implementation() const override;

    UFUNCTION(Server, Reliable)
    void ServerSprint(bool bHeld);

    UFUNCTION(Server, Reliable)
    void ServerRoll(FVector_NetQuantizeNormal Direction);

    UFUNCTION(NetMulticast, Reliable)
    void BeginRoll(FVector_NetQuantizeNormal Direction);

    UFUNCTION(Server, Reliable)
    void ServerFocus(bool bHeld);

    UFUNCTION(Server, Reliable)
    void ServerKick();

    UFUNCTION(NetMulticast, Reliable)
    void BeginKick();

    UFUNCTION(NetMulticast, Unreliable)
    void ShowKickHit(FVector_NetQuantize Point, bool bAcid, bool bSurvived);

    void LandKick();
    FTimerHandle KickContact;
    double KickEnds = 0;
    double NextKick = 0;

    void Focus();
    void ReleaseFocus();
    void StartFire();
    void StopFire();
    void UpdateFire(const FVector* InitialAim = nullptr);
    void StartReload();
    void CancelReload();
    void ResetFire();

    UFUNCTION(Server, Reliable)
    void ServerReload();

    UFUNCTION(NetMulticast, Unreliable)
    void ShowReload(bool bComplete);

    UPROPERTY(Replicated)
    int32 Spent = 0;

    UPROPERTY(Replicated)
    double ReloadEndAt = 0;

    // Remote suits animate the same cycle even though only the owner receives Spent.
    UPROPERTY(Replicated)
    float ReloadDuration = 0;

    bool bHeavyCheckpoint = false;
    bool bScoutQueued = false;
    bool bReloadAfterBurst = false;
    void Fire(FVector Aim);
    void UpdateFlash();

    UFUNCTION(Server, Reliable)
    void ServerTrigger(bool bPressed, FVector_NetQuantizeNormal Aim);

    UFUNCTION(NetMulticast, Unreliable)
    void ShowShot(const TArray<FVector_NetQuantize>& Ends, uint16 Impacts, uint16 Hits, bool bCritical, bool bAcid, EDreyPain Pain);

    UPROPERTY()
    TObjectPtr<class UDreyCrewComponent> Crew;

    UPROPERTY()
    TObjectPtr<class UCameraComponent> Camera;

    UPROPERTY()
    TObjectPtr<class USpringArmComponent> Arm;

    UPROPERTY()
    TArray<TObjectPtr<class UNiagaraSystem>> Flashes;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> Tracer;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> MetalImpact;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> WoodImpact;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> StoneImpact;

    void ShowSurfaceImpact(FVector End, FVector Direction);

    struct FTrail
    {
        TWeakObjectPtr<class UNiagaraComponent> Effect;
        FVector Start, End;
        double Started;
    };
    TArray<FTrail> Trails;

    UPROPERTY()
    TObjectPtr<class UPointLightComponent> FlashLight;

    bool bTriggerHeld = false;
    int32 BurstLeft = 0;
    double LastPredictedShot = -1;
    double TriggerDownAt = 0;
    float FocusBlend = 0;
    FTimerHandle RespawnTimer;
    double NextShot = 0;
    double RollEnds = 0;
    double NextRoll = 0;
    double DodgeUntil = 0;
    double ProtectedUntil = 0;
};
