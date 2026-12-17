#pragma once

#include "CoreMinimal.h"
#include "Brood/BroodMotion.h"
#include "Engine/HitResult.h"
#include "GameFramework/Character.h"
#include "DreyHeavy.generated.h"

class ADreyCharacter;
class ABlackpineEncounters;
class UHeavyVisualComponent;

UENUM()
enum class EDreyHeavyKind : uint8 { Springheel, Bulwark, Gallnut, Matriarch };

UENUM()
enum class EDreyQueenAction : uint8 { None, Swipe, Brood, Charge };

namespace DreySpring
{
    constexpr float Takeoff = .55f;
    constexpr float Flight = .76f;
    constexpr float Landing = Takeoff + Flight;
    constexpr float Settle = .53f;
}

namespace DreyQueen
{
    constexpr float SwipeHit = 1.05f;
    constexpr float SwipeEnd = 1.90f;
    constexpr float BroodStart = 1.60f;
    constexpr float BroodInterval = .18f;
    constexpr float BroodEnd = 3.10f;
    constexpr float ChargeStart = 1.50f;
    constexpr float ChargeEnd = 3.00f;
}

namespace DreySize
{
    // Uniform factors relative to the authored floor-pivot rigs.
    constexpr float HeavyScale(EDreyHeavyKind Kind)
    {
        switch (Kind)
        {
        case EDreyHeavyKind::Springheel: return 1.10f;
        case EDreyHeavyKind::Bulwark:    return 1.23f;
        case EDreyHeavyKind::Gallnut:    return 2.25f;
        case EDreyHeavyKind::Matriarch:  return 1.75f;
        }
        return 1.f;
    }
}

USTRUCT()
struct FDreyHeavyMove
{
    GENERATED_BODY()

    UPROPERTY()
    double Started = 0;

    UPROPERTY()
    bool bActing = false;

    UPROPERTY()
    EDreyQueenAction QueenAction = EDreyQueenAction::None;

    UPROPERTY()
    FVector_NetQuantize Focus = FVector::ZeroVector;

    // Actual time of ground contact relative to Started. Zero until touchdown.
    UPROPERTY()
    float SpringLanded = 0.f;

    UPROPERTY()
    bool bDisengaging = false;
};

UCLASS()
class DREY_API ADreyHeavy : public ACharacter
{
    GENERATED_BODY()

public:
    ADreyHeavy();
    static ADreyHeavy* Spawn(ABlackpineEncounters& Director, FVector Feet, EDreyHeavyKind Kind);
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    FVector HeadLocation() const;
    EDreyQueenAction GetQueenAction() const { return Move.QueenAction; }
    bool IsRetreating() const { return Kind == EDreyHeavyKind::Matriarch && Move.bDisengaging; }
    float HealthFraction() const { return Wound.Remaining; }
    void HitByPlayer(ADreyCharacter& Player, bool bHeadshot, int32 Damage, FVector ImpactPoint, FVector Direction);

    UPROPERTY(ReplicatedUsing=ConfigureBody)
    EDreyHeavyKind Kind = EDreyHeavyKind::Springheel;

private:
    UFUNCTION(NetMulticast, Reliable)
    void LeaveBody(FDreyWound FinalWound);

    UPROPERTY(Replicated)
    FDreyWound Wound;

    UFUNCTION()
    void ConfigureBody();

    UPROPERTY(Replicated)
    FDreyHeavyMove Move;

    UPROPERTY()
    TObjectPtr<UHeavyVisualComponent> Visual;

    UPROPERTY()
    TObjectPtr<class UStaticMeshComponent> Glob;

    UPROPERTY()
    TObjectPtr<class UPointLightComponent> GlobLight;

    UPROPERTY()
    TObjectPtr<class UInstancedStaticMeshComponent> Spray;

    TWeakObjectPtr<ADreyCharacter> Target;
    double NextAction = 0;
    double NextPath = 0;
    bool bLaunched = false;
    bool bStruck = false;
    bool bSteer = false;
    int32 Health = 0;
    int32 MaxHealth = 0;

    TWeakObjectPtr<ABlackpineEncounters> Encounters;
    double NextBrood = 0;
    double NextRush = 0;
    int32 BroodCount = 0;
    int32 BroodIndex = 0;

    FVector SteerGoal = FVector::ZeroVector;
    double FlankUntil = 0;
    float FlankSign = 1;
    FHitResult AcidFloor;

    // Only the authority owns movement sources and charge contacts.
    FVector ChargeDirection = FVector::ZeroVector;
    FVector LastChargeLocation = FVector::ZeroVector;
    uint16 ChargeMotion = 0;
    bool bChargeBlocked = false;
    bool bEntrance = false;
    TSet<TWeakObjectPtr<ADreyCharacter>> Touched;
    TMap<TWeakObjectPtr<ADreyCharacter>, uint16> Carried;

    UFUNCTION()
    void OnChargeHit(AActor* SelfActor, AActor* OtherActor, FVector NormalImpulse, const FHitResult& Hit);

    uint16 Drive(ACharacter& Body, float Seconds);
    void Release(ACharacter& Body, uint16 MotionId);
    void TurnTowardsTarget(float DegreesPerSecond);
    bool Charge(float Elapsed);
    EDreyQueenAction SelectTarget(double Now);
    void ReleaseBrood(float Elapsed);
    void EndCharge();
    bool FindAcidTarget(FVector& Aim);
    void Pursue(double Now);
    void SteerMatriarch(FVector Destination);
    void Retreat(double Now);
    void Act(float Elapsed);
    bool Pounce();
    virtual void Landed(const FHitResult& Hit) override;
    void Impact();
};
