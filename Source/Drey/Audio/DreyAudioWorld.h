#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "DreyAudio.h"
#include "DreyAudioWorld.generated.h"

class AActor;
class ACharacter;
class ADreyCharacter;
class ADreyGameState;
class UAudioComponent;
class USoundAttenuation;
class USoundClass;
class USoundConcurrency;
class USoundWave;
enum class EDreyQueenAction : uint8;

UCLASS()
class UDreyAudioWorld final : public UTickableWorldSubsystem
{
    GENERATED_BODY()

public:
    virtual void OnWorldBeginPlay(UWorld& World) override;
    virtual void OnWorldEndPlay(UWorld& World) override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;
    virtual bool IsTickable() const override { return bBlackpine || bOrbital; }

    void SetLevels(float Master, float InAmbience, float Music, float SFX);
    void UpdateCall(ADreyNibbler* Subject, EDreyNibblerPhase Phase, float Elapsed);
    void UpdateHeavy(ADreyHeavy* Subject, EDreyHeavyKind Kind, bool bActing, float Elapsed);
#if WITH_EDITOR
    void SetCapture(bool bStart);
#endif
    void MillWarning(FVector Origin, float Elapsed);
    void Roll(FVector Origin);
    void Shot(FVector Origin, EDreyLoadout Loadout, bool bHit, bool bCritical);
    void Reload(FVector Origin, EDreyLoadout Kit, bool bComplete);
    void Hurt();
    void Heal(FVector Origin);
    void Pain(FVector Origin, bool bHeavy);
    void DeathCall(ACharacter* Creature);
    void Pool(FVector Origin);
    void Impact(FName Name, FVector Origin, float Gain);

private:
    struct FCreatureStride
    {
        TOptional<FVector> Last;
        double Travel = 0;
        bool bAirborne = false;
        bool bFore = false;

        bool Contact(const ACharacter& Animal, double StepCm, bool bFlying = false);
    };

    struct FVoice
    {
        FCreatureStride Stride;
        double TouchdownAt = 0;
        TOptional<EDreyNibblerPhase> Phase;
        TWeakObjectPtr<UAudioComponent> Call;
        float NextCall = 0.f;
        bool bInPack = false;
        bool bCracked = false;
        bool bRattled = false;
        bool bInhaled = false;
        bool bLaunched = false;
    };

    struct FHeavyVoice
    {
        FCreatureStride Stride;
        TWeakObjectPtr<UAudioComponent> Call;
        EDreyQueenAction QueenAction{};
        bool bActing = false;
        int32 NextCue = 0;
        float LastElapsed = 0.f;
    };

    struct FStem
    {
        TWeakObjectPtr<UAudioComponent> Sound;
        float Gain = 0.f;
    };

    struct FStride
    {
        FVector Last = FVector::ZeroVector;
        double Distance = 0;
        int32 Index = 0;
        double RollingUntil = 0;
    };

    // Post-voice gains are independent of the gameplay envelopes below.
    float EnvironmentLevel = 1.f;
    float ScoreLevel = 1.f;
    float EffectsLevel = 1.f;
    UPROPERTY(Transient)
    TObjectPtr<USoundClass> Environment;
    UPROPERTY(Transient)
    TObjectPtr<USoundClass> Score;
    UPROPERTY(Transient)
    TObjectPtr<USoundClass> Effects;

    UPROPERTY(Transient)
    TMap<FName, TObjectPtr<USoundWave>> Waves;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> Nearby;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> Reveal;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> Yard;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> Approach;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> Spillway;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> PawRange;
    UPROPERTY(Transient)
    TObjectPtr<USoundAttenuation> ThudRange;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Chatter;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Calls;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Pounces;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Steps;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Paws;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Thuds;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Rolls;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Impacts;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Shots;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Reloads;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Confirmations;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> Acid;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> HeavyCalls;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> SpringheelCalls;
    UPROPERTY(Transient)
    TObjectPtr<USoundConcurrency> GallnutCalls;

    TArray<TWeakObjectPtr<UAudioComponent>> Pools;
    TMap<TWeakObjectPtr<ADreyHeavy>, FHeavyVoice> Heavies;
    TMap<TWeakObjectPtr<ADreyNibbler>, FVoice> Voices;
    TMap<TWeakObjectPtr<ADreyCharacter>, FStride> Strides;
    TWeakObjectPtr<UAudioComponent> Bed;
    TWeakObjectPtr<UAudioComponent> Rain;
    TWeakObjectPtr<UAudioComponent> Creek;
    TWeakObjectPtr<UAudioComponent> Falls;
    float FallsGain = 0.f;
    TWeakObjectPtr<UAudioComponent> Wildlife;
    TWeakObjectPtr<UAudioComponent> Descent;
    TWeakObjectPtr<UAudioComponent> Turbine;
    TWeakObjectPtr<UAudioComponent> Alarm;
    TWeakObjectPtr<UAudioComponent> ApproachCall;
    FStem Explore, Combat, Extraction;
    TWeakObjectPtr<UAudioComponent> LobbyMusic;
    FName LobbyTrack, CombatTrack, ExtractionTrack;
    double CombatMusicUntil = 0;
    double ExplorePlayhead = 0;
    double CombatPlayhead = 0;

    uint8 LastRelays = 0;
    bool bWasBridgeOpen = false;
    bool bHaveSnapshot = false;
    bool bHadCore = false;
    FVector LastDrop = FVector::ZeroVector;
    FVector Station = FVector::ZeroVector;
    bool bWasDocked = false;
    bool bHeardApproach = false;
    bool bBoarding = false;
    bool bBonusComplete = false;
    bool bEnded = false;
    double ThreatUntil = 0;
    double SwarmUntil = 0;
    double WarningUntil = 0;
    TMap<FName, double> NextTurnCue;
    double NextPain = 0;
    double NextYelp = 0;
    TWeakObjectPtr<ADreyCharacter> ListenerPawn;
    TWeakObjectPtr<UAudioComponent> Breathing;
    bool bTorchOn = true;
    double NextHit = 0;
    double NextRattle = 0;
    double NextPounce = 0;
    double NextPaw = 0;
    double NextThud = 0;
#if WITH_EDITOR
    bool bCapturing = false;
#endif

    bool bBlackpine = false;
    bool bOrbital = false;
    bool bWarned = false;
    double LandAt = 0;
    bool bHatchLatched = false;
    double QuietUntil = 0;
    double NextWildlife = 5;
    double NextDrop = 1;
    float Shelter = 0.f;
    float LastShelter = -1.f;
    double NextMovement = 0;
    double CombatUntil = 0;
    float Ambience = 1.f;

    USoundWave* Wave(FName Name) const;
    UAudioComponent* Create2D(USoundClass* Channel, FName Name, float Gain = 1.f, float Pitch = 1.f,
        USoundConcurrency* Group = nullptr);
    UAudioComponent* Play2D(USoundClass* Channel, FName Name, float Gain, float Pitch = 1.f,
        float Offset = 0.f, USoundConcurrency* Group = nullptr);
    UAudioComponent* PlayAt(USoundClass* Channel, USoundWave* Sound, FVector Position, float Gain,
        float Pitch, float Offset, USoundAttenuation* Range, USoundConcurrency* Group = nullptr,
        AActor* Follow = nullptr);
    void Lobby();
    void Suit(ADreyCharacter* Player);
    void Forest(const FVector& Listener, float DeltaTime);
    void WaterContact(USoundClass* Channel, FVector Position, float Gain, float Pitch);
    void Mission(const ADreyGameState& State, const FVector& Listener);
    void StopMusic(float Fade);
    void Footsteps(const FVector& Listener);
    void CreatureFootsteps(const FVector& Listener, double Now);
};
