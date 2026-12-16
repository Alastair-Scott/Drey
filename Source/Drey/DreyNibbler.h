#pragma once

#include "CoreMinimal.h"
#include "Brood/BroodMotion.h"
#include "GameFramework/Character.h"
#include "DreyNibbler.generated.h"

class ADreyCharacter;
class UNibblerVisualComponent;

UENUM()
enum class EDreyNibblerPhase : uint8 { Forage, Flee, Turn, Chase, Attack };

enum class EDreyNibblerHit : uint8 { Body, Head, Kick };

namespace DreyTurn
{
    constexpr float Stare = 1.4f;
    constexpr float Launch = 4.8f;
    constexpr float Attack = 0.72f;
}

namespace DreySize
{
    constexpr float MutantScale = 1.05f;
    inline float SmallScale(EDreyNibblerPhase Phase, float Elapsed)
    {
        if (Phase == EDreyNibblerPhase::Turn)
            return FMath::Lerp(1.f, MutantScale, FMath::SmoothStep(DreyTurn::Stare, DreyTurn::Launch, Elapsed));
        return Phase == EDreyNibblerPhase::Chase || Phase == EDreyNibblerPhase::Attack ? MutantScale : 1.f;
    }
}

USTRUCT()
struct FDreyNibblerState
{
    GENERATED_BODY()

    UPROPERTY()
    EDreyNibblerPhase Phase = EDreyNibblerPhase::Forage;

    UPROPERTY()
    double Started = 0;

    UPROPERTY()
    bool bBroodAirborne = false;
};

UCLASS()
class DREY_API ADreyNibbler : public ACharacter
{
    GENERATED_BODY()

public:
    ADreyNibbler();
    static ADreyNibbler* Spawn(UWorld* World, FVector Feet, bool bMutant = false);
    void BeginTurn(APawn* Witness);
    bool IsHostile() const;
    bool IsBroodAirborne() const { return State.bBroodAirborne; }
    static ADreyNibbler* LaunchBrood(UWorld* World, FVector Mouth, FVector Velocity);
    virtual void Landed(const FHitResult& Hit) override;
    void HitByPlayer(ADreyCharacter& Player, EDreyNibblerHit Hit, int32 Damage, FVector ImpactPoint, FVector Direction);
    FVector HeadLocation() const;
    virtual void Tick(float DeltaSeconds) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
    void FleeTo(FVector Feet);
    static ADreyNibbler* SpawnAt(UWorld* World, FVector Feet, TSubclassOf<ADreyNibbler> Species, bool bMutant);

private:
    UFUNCTION(NetMulticast, Reliable)
    void LeaveBody(FDreyWound FinalWound, FVector_NetQuantizeNormal KickDirection);

    UPROPERTY(Replicated)
    FDreyWound Wound;

    void UpdateSize(float Elapsed);

    UPROPERTY(ReplicatedUsing=OnRep_State)
    FDreyNibblerState State;

    UFUNCTION()
    void OnRep_State(const FDreyNibblerState& Previous);

    UPROPERTY()
    TObjectPtr<UNibblerVisualComponent> Visual;

    TWeakObjectPtr<ADreyCharacter> Target;
    FVector Escape = FVector::ZeroVector;
    double RepathAt = 0;
    double NextBite = 0;
    bool bSteer = false;
    bool bBit = false;
    static constexpr int32 MaxHealth = 36;
    int32 Health = MaxHealth;

    void Enter(EDreyNibblerPhase Phase);
    void Think(float Elapsed);
    void MoveTowards(const FVector& Goal);
    void Face(const FVector& Point);
    void FindTarget();
};

// Permanent wildlife at Pod Hollow shares the base rig, movement and calls.
UCLASS()
class DREY_API ADreySquirrel final : public ADreyNibbler
{
    GENERATED_BODY()

public:
    static ADreySquirrel* Spawn(UWorld* World, FVector Feet);
    using ADreyNibbler::FleeTo;

private:
    using ADreyNibbler::BeginTurn;
};
