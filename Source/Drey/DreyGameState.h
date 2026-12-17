#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "DreyGameState.generated.h"

class ADreyCharacter;
class UNiagaraSystem;

UENUM()
enum class EDreyBonus : uint8 { Hidden, Active, Complete };

// Shared knowledge advances along Blackpine independently of interaction eligibility.
UENUM()
enum class EDreyDiscovery : uint8 { None, Bridge, Controls, Station, Core, Pad };

enum class EDreyGoal : uint8 { RelayA, RelayB, Archive, Beacon, Shuttle, Bridge, None };
class UMaterialInterface;

USTRUCT()
struct FDreyFlightEntry
{
    GENERATED_BODY()

    UPROPERTY()
    FString Name;

    UPROPERTY()
    int32 Kills = 0;

    UPROPERTY()
    int32 Specials = 0;

    UPROPERTY()
    int32 Damage = 0;
};

UCLASS()
class DREY_API ADreyGameState : public AGameStateBase
{
    GENERATED_BODY()

public:
    ADreyGameState();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

    void ObserveLandmarks(TConstArrayView<ADreyCharacter*> Crew);

    UPROPERTY(Replicated)
    EDreyDiscovery Discovery = EDreyDiscovery::None;

    UPROPERTY(Replicated)
    uint8 Relays = 0;

    // The server latches both relays, then authorises crossing at the end of travel.
    UPROPERTY(Replicated)
    double RelayExpiresAt = 0;

    UPROPERTY(Replicated)
    double BridgeStartedAt = 0;

    UPROPERTY(Replicated)
    bool bBridgeOpen = false;

    static constexpr double BridgeDuration = 60.0;
    static constexpr double ExtractionDuration = 180.0;
    static constexpr double MatriarchArrival = 30.0;
    int32 RelayWindow() const;
    double BridgeSecondsLeft() const;

    UPROPERTY(Replicated)
    bool bCoreTaken = false;

    UPROPERTY(Replicated)
    TObjectPtr<ADreyCharacter> Carrier;

    UPROPERTY(Replicated)
    FVector_NetQuantize DroppedCore = FVector::ZeroVector;

    UPROPERTY(Replicated)
    double DockedAt = 0;

    UPROPERTY(Replicated)
    bool bExtracted = false;

    UPROPERTY(Replicated)
    bool bFailed = false;

    UPROPERTY(Replicated)
    EDreyBonus MatriarchBonus = EDreyBonus::Hidden;

    // Freeze the roster at mission end, independent of later disconnects.
    UPROPERTY(Replicated)
    TArray<FDreyFlightEntry> FlightLog;

    UPROPERTY(Replicated)
    int32 MissionSeconds = 0;

    UPROPERTY(Replicated)
    double ReturnAt = 0;

    void UpdateBonus(EDreyBonus Next);
    bool Finished() const { return bFailed || bExtracted; }
    double SecondsLeft() const;
    EDreyGoal GoalFor(const ADreyCharacter* Player) const;
    FVector LocationOf(EDreyGoal Goal) const;
    bool InReach(const ADreyCharacter* Player, EDreyGoal Goal) const;
    void Interact(ADreyCharacter* Player);
    void DropCore(ADreyCharacter* Player);
    void CheckCrew();
    void ReturnToLobby();
    FVector Checkpoint() const;

    UFUNCTION(NetMulticast, Unreliable)
    void PlayAcid(FVector_NetQuantize Origin);

    void ShowWound(FVector Position, bool bGoo) const;

    // Call once on the server when a creature dies. Only the cue travels over the network.
    UFUNCTION(NetMulticast, Unreliable, BlueprintCallable, Category="Drey|Effects")
    void PlayCreatureDeath(FVector_NetQuantize Origin, bool bHeadshot, bool bGallnut);

    UFUNCTION(NetMulticast, Unreliable)
    void PlayMillWarning(FVector Origin, double Started);

private:
    TMap<EDreyGoal, FVector> Markers;
    void Finish(bool bSuccess);
    void CreateRecoveryVisuals();
    void FindTrailLights();
    void UpdateTrailLights();

    struct FTrailLight
    {
        TWeakObjectPtr<class ULightComponent> Light;
        TWeakObjectPtr<class UMaterialInstanceDynamic> Glass;
        float Intensity;
        float Offset;
    };
    TArray<FTrailLight> TrailLights;

    void CreateSpillway();
    void UpdateSpillway();
    void ExpireRelay();

    UPROPERTY()
    TObjectPtr<class UBoxComponent> BridgeBarrier;

    TWeakObjectPtr<AActor> WestLeaf;
    TWeakObjectPtr<AActor> EastLeaf;
    TWeakObjectPtr<class UStaticMeshComponent> RelayHandles[2];
    double LastBridgeAngle = -1;

    void CreateRain();
    void UpdateRain();

    UPROPERTY()
    TObjectPtr<class UInstancedStaticMeshComponent> Rain;

    double MissionStarted = 0;
    double LiftOff = 0;

    UPROPERTY()
    TObjectPtr<UStaticMesh> Box;

    UPROPERTY()
    TObjectPtr<UStaticMesh> Cylinder;

    UPROPERTY()
    TObjectPtr<UMaterialInterface> Emissive;

    UPROPERTY()
    TObjectPtr<USceneComponent> Shuttle;

    UPROPERTY(Transient)
    TObjectPtr<USceneComponent> ShuttleRamp;

    UPROPERTY()
    TObjectPtr<USceneComponent> CoreVisual;

    TWeakObjectPtr<class USkeletalMesh> MountedSuit;

    UPROPERTY()
    TArray<TObjectPtr<UStaticMeshComponent>> Lamps;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> Blood;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> Headshot;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> Rupture;

    UPROPERTY()
    TObjectPtr<UNiagaraSystem> Gallnut;

    UPROPERTY()
    TObjectPtr<UMaterialInterface> Spatter;
};
