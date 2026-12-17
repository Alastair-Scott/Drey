#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "BlackpineEncounters.generated.h"

class ADreyCharacter;
class ADreyNibbler;
class ADreySquirrel;
class ADreyHeavy;
class ADreyGameState;
class APlayerController;

// One non-replicated director per mission. The creatures own their replicated phases.
UCLASS()
class DREY_API ABlackpineEncounters : public AActor
{
    GENERATED_BODY()

public:
    ABlackpineEncounters();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

    // The queen owns the warning clock. Each scheduled index requests one real mutant.
    int32 BroodCapacity() const;
    bool SpitNibbler(ADreyHeavy& Queen, FVector Mouth, const ADreyCharacter& Target, int32 Index, int32 Count);

    // Bring the next scheduled pack forward without bypassing wave or population limits.
    void CoverRetreat() { NextPadPack = 0; }

private:
    int32 SwarmRoom(TConstArrayView<ADreyCharacter*> Crew, int32& Nearby) const;
    using FGroup = TArray<TWeakObjectPtr<ADreyNibbler>>;
    void StageAnimal(FGroup& Group, FVector Point);
    int32 StartTurns(FGroup& Group, TConstArrayView<ADreyCharacter*> Crew, bool bForce);
    void StagePack(int32 Route);
    void UpdateTrails(TConstArrayView<ADreyCharacter*> Crew);
    void UpdatePack(int32 Route, TConstArrayView<ADreyCharacter*> Crew);
    void UpdatePad(TConstArrayView<ADreyCharacter*> Crew, ADreyGameState& State, double Now);
    void UpdateWaves(TConstArrayView<ADreyCharacter*> Crew, ADreyGameState& State, double Now);

    TWeakObjectPtr<ADreySquirrel> Foragers[4];
    TWeakObjectPtr<ADreyNibbler> Subjects[2];
    bool Turned[2] = {};
    int32 NextPack[2] = {};
    double PackReady[2] = {};
    TSet<TWeakObjectPtr<APlayerController>> Witnesses;

    FGroup PathAnimals[2];
    int32 StagedCount[2] = {};
    FGroup YardAnimals;
    int32 YardTurns = 0;
    double RegroupUntil = -1;

    // One active roster. Later events discard all unused reinforcements.
    int32 CurrentWave = -1;
    double WaveStarted = 0;
    double NextPadPack = 0;
    FVector PreviousApproach = FVector::ZeroVector;
    int32 WaveCrew = 0;
    int32 LastPulse = -1;
    int32 NextSpecial = 0;
    int32 Released = 0;
    bool bRetired = false;
    FGroup Swarm;
    FGroup Brood;
    TArray<TWeakObjectPtr<ADreyHeavy>> Specials;
    int32 TotalReleased = 0;
    int32 PeakNearby = 0;
};
