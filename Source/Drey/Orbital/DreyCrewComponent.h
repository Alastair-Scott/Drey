#pragma once

#include "CoreMinimal.h"
#include "../DreyLoadout.h"
#include "Components/ActorComponent.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "DreyCrewComponent.generated.h"

class AController;
class APawn;
class APlayerController;
class UAnimSequence;
class UBlendSpace;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

// Server-only data. Game instances survive the non-seamless flight, controllers do not.
UCLASS()
class UDreyCrewManifest : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    void Capture(UWorld& Lobby);
    int32 Resolve(const APlayerController& Player, EDreyLoadout& OutLoadout);

private:
    struct FReservation
    {
        FString Key;
        EDreyLoadout Loadout = EDreyLoadout::Lead;
    };
    TArray<FReservation> Reservations;
};

UCLASS()
class DREY_API UDreyCrewComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UDreyCrewComponent();

    // Shared cosmetics for the mission pawn and the local fitting room.
    static USkeletalMeshComponent* AttachProp(USkeletalMeshComponent& Pilot);
    static UStaticMeshComponent* AttachMedicPouch(USkeletalMeshComponent& Pilot);
    static FVector Equip(USkeletalMeshComponent& Prop, UStaticMeshComponent& Pack, int32 Slot, EDreyLoadout Role);

    // Cosmetic hooks. The character owns movement and multicasts accepted rolls.
    void PlayRoll(FVector WorldDirection, float Duration);
    void PlayKick(float Duration);
    void PlayPulse();
    void PlayFlash(class UNiagaraSystem* System, float Scale) const;
    void SetFocused(bool bFocused);
    // Driven by the character on every machine. Negative cancels, 0..1 is one cycle.
    void SetReloadProgress(float Progress);
    FVector GetPulseOrigin() const;

    EDreyLoadout GetLoadout() const { return Loadout; }
    int32 GetSuitIndex() const { return SuitIndex; }
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void BeginPlay() override;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType,
        FActorComponentTickFunction* ThisTickFunction) override;

private:
    UFUNCTION()
    void OnControllerChanged(APawn* Pawn, AController* OldController, AController* NewController);

    UFUNCTION()
    void ApplySuit();

    UPROPERTY(ReplicatedUsing=ApplySuit)
    int32 SuitIndex = INDEX_NONE;

    UPROPERTY(ReplicatedUsing=ApplySuit)
    EDreyLoadout Loadout = EDreyLoadout::Lead;

    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Mesh;

    UPROPERTY(Transient)
    TObjectPtr<UBlendSpace> Locomotion;

    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> Jump;

    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> Fall;

    UPROPERTY(Transient)
    TObjectPtr<UAnimSequence> Land;

    UPROPERTY()
    TArray<TObjectPtr<class USkeletalMesh>> Props;

    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Held;

    UPROPERTY(Transient)
    TObjectPtr<UStaticMeshComponent> MedicPouch;

    static FVector FitProp(USkeletalMeshComponent& Prop, EDreyLoadout Role, float Scale = 1.f);

    FVector Tip = FVector::ZeroVector;
    int32 RenderedSlot = INDEX_NONE;
    EDreyLoadout RenderedKit = EDreyLoadout::Lead;
    FVector RollDirection = FVector::ZeroVector;
    double RollStarted = 0.0;
    float RollDuration = 0.f;
    double KickStarted = 0;
    float KickDuration = 0.f;
    double PulseStarted = -1.0;
    float PoseWeight = 0.f;
    float ReloadProgress = 0.f;
    float ReloadWeight = 0.f;
    bool bReloading = false;
    bool bFocusHeld = false;
    bool bWasFalling = false;
};
