#include "DreyAudio.h"
#include "DreyAudioWorld.h"
#include "../DreyCharacter.h"
#include "../DreyGameState.h"
#include "../DreyHeavy.h"
#include "../DreyNibbler.h"
#include "../DreyLoadout.h"
#include "../Orbital/OrbitalGameMode.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundSubmix.h"
#include "Sound/SoundWave.h"
#if WITH_EDITOR
#include "Audio.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogDreyAudio, Log, All);

namespace DreyAudio
{
    void SetLevels(UWorld* World, float Master, float Ambience, float Music, float SFX)
    {
        // Settings can begin play before audio. Don't gate this on IsTickable().
        if (auto* Mix = World ? World->GetSubsystem<UDreyAudioWorld>() : nullptr)
            Mix->SetLevels(Master, Ambience, Music, SFX);
    }

    float StationShelter(FVector Position)
    {
        // Station 09's roof in Tools/Blackpine/valley.py. Blend over the two open thresholds.
        if (Position.Z < 3500 || Position.Z > 4265) return 0.f;
        const double X = 1800.0 - FMath::Abs(Position.X - 53700.0);
        const double Y = 1150.0 - FMath::Abs(Position.Y + 16200.0);
        return FMath::SmoothStep(-75.f, 75.f, float(FMath::Min(X, Y)));
    }

    static UDreyAudioWorld* Mixer(UWorld* World)
    {
        auto* Mix = World ? World->GetSubsystem<UDreyAudioWorld>() : nullptr;
        return Mix && Mix->IsTickable() ? Mix : nullptr;
    }

    void UpdateNibbler(ADreyNibbler* Subject, EDreyNibblerPhase Phase, float Elapsed)
    {
        if (auto* Mix = Mixer(IsValid(Subject) ? Subject->GetWorld() : nullptr))
        {
            Mix->UpdateCall(Subject, Phase, FMath::Max(Elapsed, 0.f));
        }
    }

    void UpdateHeavy(ADreyHeavy* Subject, EDreyHeavyKind Kind, bool bActing, float Elapsed)
    {
        if (auto* Mix = Mixer(IsValid(Subject) ? Subject->GetWorld() : nullptr))
            Mix->UpdateHeavy(Subject, Kind, bActing, FMath::Max(Elapsed, 0.f));
    }

    void PlayDeath(UWorld* World, FVector Origin, bool bHeadshot, bool bGallnut)
    {
        if (auto* Mix = Mixer(World))
        {
            if (bHeadshot || !bGallnut)
                Mix->Impact(bHeadshot ? TEXT("HeadBurst") : TEXT("Blood"), Origin, bHeadshot ? .76f : .52f);
            if (bGallnut)
            {
                Mix->Impact(TEXT("Goo"), Origin, .52f);
            }
        }
    }

    void PlayDeathCall(ACharacter* Creature)
    {
        if (auto* Mix = Mixer(Creature->GetWorld()))
            Mix->DeathCall(Creature);
    }

    void PlayPain(UWorld* World, FVector Origin, bool bHeavy)
    {
        if (auto* Mix = Mixer(World))
            Mix->Pain(Origin, bHeavy);
    }

    void PlayAcid(UWorld* World, FVector Origin)
    {
        if (auto* Mix = Mixer(World))
            Mix->Pool(Origin);
    }

    void PlayRoll(UWorld* World, FVector Origin)
    {
        if (auto* Mix = Mixer(World))
            Mix->Roll(Origin);
    }

    void PlayShot(UWorld* World, FVector Origin, EDreyLoadout Loadout, bool bHit, bool bCritical)
    {
        if (auto* Mix = Mixer(World))
            Mix->Shot(Origin, Loadout, bHit, bCritical);
    }

    void PlayReload(UWorld* World, FVector Origin, EDreyLoadout Kit, bool bComplete)
    {
        if (auto* Mix = Mixer(World))
            Mix->Reload(Origin, Kit, bComplete);
    }

    void PlayHurt(UWorld* World)
    {
        if (auto* Mix = Mixer(World))
            Mix->Hurt();
    }

    void PlayHeal(UWorld* World, FVector Origin)
    {
        if (auto* Mix = Mixer(World))
            Mix->Heal(Origin);
    }

    void PlayMillWarning(UWorld* World, FVector Origin, float Elapsed)
    {
        if (auto* Mix = Mixer(World))
        {
            Mix->MillWarning(Origin, FMath::Max(Elapsed, 0.f));
        }
    }

    // A downed player still owns their pawn while watching a teammate.
    static const APawn* ViewingPawn(const APlayerController* PC)
    {
        if (!PC) return nullptr;
        if (const auto* Target = Cast<APawn>(PC->GetViewTarget())) return Target;
        return PC->GetPawn();
    }

    static FName Variant(const TCHAR* Prefix)
    {
        return FName(*FString::Printf(TEXT("%s_0%d"), Prefix, FMath::RandRange(1, 3)));
    }

    // Match the right bank in Tools/Blackpine/valley.py, in world centimetres.
    static FVector WaterPoint(const FVector& Listener)
    {
        static const FVector Bank[] = {
            {4630,2490,-329}, {9620,5220,-629}, {13400,5760,-629},
            {19740,4740,-529}, {22400,3720,-329}
        };
        FVector Best = Bank[0];
        for (int32 Index = 1; Index < UE_ARRAY_COUNT(Bank); ++Index)
        {
            const FVector Point = FMath::ClosestPointOnSegment(Listener, Bank[Index-1], Bank[Index]);
            if (FVector::DistSquared(Listener, Point) < FVector::DistSquared(Listener, Best))
            {
                Best = Point;
            }
        }
        return Best;
    }
}

TStatId UDreyAudioWorld::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UDreyAudioWorld, STATGROUP_Tickables);
}

void UDreyAudioWorld::SetLevels(float Master, float InAmbience, float Music, float SFX)
{
    Master = FMath::Clamp(Master, 0.f, 1.f);
    EnvironmentLevel = Master * FMath::Clamp(InAmbience, 0.f, 1.f);
    ScoreLevel = Master * FMath::Clamp(Music, 0.f, 1.f);
    EffectsLevel = Master * FMath::Clamp(SFX, 0.f, 1.f);

    // Mute the output, leaving active voices, their fades and score clock alone.
    if (Environment) Environment->Properties.DefaultSubmix->SetSubmixOutputVolume(this, EnvironmentLevel);
    if (Score) Score->Properties.DefaultSubmix->SetSubmixOutputVolume(this, ScoreLevel);
    if (Effects) Effects->Properties.DefaultSubmix->SetSubmixOutputVolume(this, EffectsLevel);
}

void UDreyAudioWorld::OnWorldBeginPlay(UWorld& World)
{
    Super::OnWorldBeginPlay(World);
    if (!World.IsGameWorld() || World.IsNetMode(NM_DedicatedServer) || !World.AllowAudioPlayback()
        || !GEngine || !GEngine->UseSound())
    {
        return;
    }

    const FString Map = UGameplayStatics::GetCurrentLevelName(&World);
    bBlackpine = Map == TEXT("L_Blackpine");
    bOrbital = Map == TEXT("L_Orbital");
    if (!IsTickable()) return;

    FAudioDeviceHandle Device = World.GetAudioDevice();
    if (!Device)
    {
        bBlackpine = bOrbital = false;
        return;
    }

    // Component overrides keep the shared wave assets untouched across PIE worlds.
    auto Channel = [&Device, this](float Level)
    {
        auto* Output = NewObject<USoundSubmix>(GetTransientPackage(), NAME_None, RF_Transient);
        Output->bAutoDisable = false;
        Device->RegisterSoundSubmix(Output, true);
        Output->SetSubmixOutputVolume(this, Level);

        auto* Route = NewObject<USoundClass>(GetTransientPackage(), NAME_None, RF_Transient);
        Route->Properties.DefaultSubmix = Output;
        Route->Properties.bReverb = false; // No parallel send bypassing the slider.
        Device->RegisterSoundClass(Route);
        return Route;
    };
    Environment = Channel(EnvironmentLevel);
    Score = Channel(ScoreLevel);
    Effects = Channel(EffectsLevel);

    // Load only this map's palette once. Keep paths out of gameplay ticks.
    auto Load = [this](const TCHAR* Folder, const TCHAR* Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Audio/%s/%s.%s"), Folder, Name, Name);
        if (USoundWave* Sound = LoadObject<USoundWave>(nullptr, *Path))
        {
            Waves.Add(FName(Name), Sound);
        }
        else
        {
            UE_LOG(LogDreyAudio, Warning, TEXT("Missing %s"), *Path);
        }
    };

    // Pick once per map, so a break in combat never changes the arrangement.
    auto PickMusic = [&Load](const TCHAR* A, const TCHAR* B)
    {
        const TCHAR* Name = FMath::RandBool() ? A : B;
        Load(TEXT("Music"), Name);
        return FName(Name);
    };
    if (bOrbital)
    {
        LobbyTrack = PickMusic(TEXT("OrbitalA_Loop"), TEXT("OrbitalB_Loop"));
        Load(TEXT("Orbital"), TEXT("PodLatch"));
        Load(TEXT("Orbital"), TEXT("Descent"));
    }
    else
    {
        for (const TCHAR* Name : {TEXT("Canopy_Loop"), TEXT("Creek_Loop"), TEXT("PineCreak")})
            Load(TEXT("Wilds"), Name);
        for (const TCHAR* Name : {TEXT("Flee"), TEXT("TurnCracks"), TEXT("TurnRattle"), TEXT("TurnBreath")})
            Load(TEXT("Nibbler"), Name);
        for (int32 Index = 1; Index <= 4; ++Index)
        {
            Load(TEXT("Crew"), *FString::Printf(TEXT("ForestStep_0%d"), Index));
            Load(TEXT("Crew"), *FString::Printf(TEXT("SteelStep_0%d"), Index));
        }
        for (int32 Index = 1; Index <= 3; ++Index)
        {
            Load(TEXT("Crew"), *FString::Printf(TEXT("Hurt_0%d"), Index));
            Load(TEXT("Wilds"), *FString::Printf(TEXT("Birds_0%d"), Index));
            for (const TCHAR* Prefix : {TEXT("Forage"), TEXT("Chitter"), TEXT("Rattle")})
                Load(TEXT("Nibbler"), *FString::Printf(TEXT("%s_0%d"), Prefix, Index));
            for (const TCHAR* Prefix : {TEXT("Lead"), TEXT("Scout"), TEXT("Heavy"), TEXT("Medic"), TEXT("Bite"), TEXT("Paw"), TEXT("Stomp")})
                Load(TEXT("Combat"), *FString::Printf(TEXT("%s_0%d"), Prefix, Index));
        }
        for (const TCHAR* Name : {TEXT("Switch"), TEXT("Breathing_Loop"), TEXT("Harness"), TEXT("ReloadLead"), TEXT("ReloadHeavy"), TEXT("ReloadMedic"),
                                  TEXT("LockLead"), TEXT("LockScout"), TEXT("LockHeavy"), TEXT("LockMedic")})
            Load(TEXT("Crew"), Name);
        Load(TEXT("Mill"), TEXT("StackWarning"));
        Load(TEXT("Mill"), TEXT("Relay"));
        Load(TEXT("Mill"), TEXT("Turbine_Loop"));
        Load(TEXT("Station"), TEXT("CoreAlarm_Loop"));
        for (const TCHAR* Name : {TEXT("PawPain"), TEXT("HeavyPain"), TEXT("PawDeath"), TEXT("HeavyDeath"),
                                  TEXT("Hit"), TEXT("Critical"), TEXT("Medkit"),
                                  TEXT("SpringCry"), TEXT("SpringFlight"), TEXT("SpringLand"),
                                  TEXT("BulwarkCall"), TEXT("BulwarkRush"), TEXT("BulwarkStop"),
                                  TEXT("GallnutCall"), TEXT("GallnutCast"), TEXT("AcidPool")})
            Load(TEXT("Combat"), Name);
        for (const TCHAR* Name : {TEXT("QueenDeath"), TEXT("QueenSwipe"), TEXT("QueenBrood"), TEXT("QueenCharge"),
                                  TEXT("QueenHalt"), TEXT("BroodLaunch"), TEXT("QueenApproach")})
            Load(TEXT("Matriarch"), Name);
        CombatTrack = PickMusic(TEXT("BlackpineA_Loop"), TEXT("BlackpineB_Loop"));
        ExtractionTrack = PickMusic(TEXT("MatriarchA_Loop"), TEXT("MatriarchB_Loop"));
        for (const TCHAR* Name : {TEXT("Explore_Loop"), TEXT("Tension_Loop")})
            Load(TEXT("Score"), Name);
        for (const TCHAR* Name : {TEXT("Select"), TEXT("PodLatch"), TEXT("Ready"), TEXT("Unready"), TEXT("Bay_Loop")})
            Load(TEXT("Orbital"), Name);
        for (const TCHAR* Name : {TEXT("Blood"), TEXT("HeadBurst"), TEXT("Goo")})
            Load(TEXT("Effects"), Name);

        auto Range = [this](float Inner, float Outer)
        {
            auto* Asset = NewObject<USoundAttenuation>(this);
            Asset->Attenuation.bAttenuate = true;
            Asset->Attenuation.bSpatialize = true;
            Asset->Attenuation.AttenuationShapeExtents = FVector(Inner, 0, 0);
            Asset->Attenuation.FalloffDistance = Outer - Inner;
            return Asset;
        };
        Nearby = Range(440.f, 2200.f);
        Reveal = Range(3200.f, 4500.f);
        Yard = Range(2500.f, 6200.f);
        Approach = Range(6400.f, 12000.f);
        Spillway = Range(900.f, 4300.f);
        PawRange = Range(1600.f, 4500.f);
        ThudRange = Range(1800.f, 5600.f);
        // Separate budgets keep a swarm or four sprinting players from stealing special cues.
        auto Budget = [this](int32 Limit)
        {
            auto* Group = NewObject<USoundConcurrency>(this);
            Group->Concurrency.MaxCount = Limit;
            Group->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::StopFarthestThenOldest;
            Group->Concurrency.VoiceStealReleaseTime = .025f;
            return Group;
        };
        Calls = Budget(2);
        Pounces = Budget(2);
        Steps = Budget(5);
        Paws = Budget(2);
        Thuds = Budget(3);
        Rolls = Budget(4);
        Impacts = Budget(4);
        Shots = Budget(6);
        Reloads = Budget(4);
        Confirmations = Budget(2);
        Acid = Budget(2);
        HeavyCalls = Budget(3);
        SpringheelCalls = Budget(2);
        GallnutCalls = Budget(2);
    }
    UE_LOG(LogDreyAudio, Display, TEXT("%s audio loaded %d waves"), *Map, Waves.Num());
}

void UDreyAudioWorld::OnWorldEndPlay(UWorld& World)
{
#if WITH_EDITOR
    if (bCapturing) SetCapture(false);
#endif
    bBlackpine = bOrbital = false;
    StopMusic(0.f);
    for (auto Layer : {Bed, Rain, Creek, Falls, Wildlife, Descent, Turbine, Alarm, LobbyMusic, Breathing})
    {
        if (Layer.IsValid()) Layer->Stop();
    }
    if (FAudioDeviceHandle Device = World.GetAudioDevice())
    {
        for (USoundClass* Route : {Environment.Get(), Score.Get(), Effects.Get()})
        {
            if (!Route) continue;
            Device->UnregisterSoundClass(Route);
            Device->UnregisterSoundSubmix(Route->Properties.DefaultSubmix, false);
        }
    }
    Environment = nullptr;
    Score = nullptr;
    Effects = nullptr;
    Super::OnWorldEndPlay(World);
}

USoundWave* UDreyAudioWorld::Wave(FName Name) const
{
    return Waves.FindRef(Name).Get();
}

UAudioComponent* UDreyAudioWorld::Create2D(USoundClass* Channel, FName Name, float Gain, float Pitch,
    USoundConcurrency* Group)
{
    auto* Audio = UGameplayStatics::CreateSound2D(this, Wave(Name), Gain, Pitch, 0.f, Group);
    if (Audio) Audio->SoundClassOverride = Channel;
    return Audio;
}

UAudioComponent* UDreyAudioWorld::Play2D(USoundClass* Channel, FName Name, float Gain, float Pitch,
    float Offset, USoundConcurrency* Group)
{
    auto* Audio = Create2D(Channel, Name, Gain, Pitch, Group);
    if (Audio)
    {
        Audio->Play(Offset);
        UE_LOG(LogDreyAudio, VeryVerbose, TEXT("Local %s"), *Name.ToString());
    }
    return Audio;
}

UAudioComponent* UDreyAudioWorld::PlayAt(USoundClass* Channel, USoundWave* Sound, FVector Position,
    float Gain, float Pitch, float Offset, USoundAttenuation* Range, USoundConcurrency* Group, AActor* Follow)
{
    if (!Sound || (Follow && !Follow->GetRootComponent())) return nullptr;

    // Like SpawnSoundAtLocation/Attached, but assign the route before the first audio buffer.
    FAudioDevice::FCreateComponentParams Params(GetWorld(), Follow);
    Params.SetLocation(Position);
    Params.AttenuationSettings = Range;
    Params.bStopWhenOwnerDestroyed = Follow != nullptr;
    if (Group) Params.ConcurrencySet.Add(Group);
    auto* Audio = FAudioDevice::CreateComponent(Sound, Params);
    if (!Audio) return nullptr;

    if (Follow)
        Audio->AttachToComponent(Follow->GetRootComponent(), FAttachmentTransformRules::SnapToTargetNotIncludingScale);
    Audio->SoundClassOverride = Channel;
    Audio->SetVolumeMultiplier(Gain);
    Audio->SetPitchMultiplier(Pitch);
    if (Group == HeavyCalls.Get() || Group == SpringheelCalls.Get() ||
        Group == GallnutCalls.Get() || Range == Yard.Get() || Range == Approach.Get())
    {
        Audio->bOverridePriority = true;
        Audio->Priority = 4.f;
    }
    Audio->bAllowSpatialization = Params.ShouldUseAttenuation();
    Audio->bAutoDestroy = true;
    Audio->Play(Offset);
    UE_LOG(LogDreyAudio, VeryVerbose, TEXT("Spatial %s"), *Sound->GetName());
    return Audio;
}

void UDreyAudioWorld::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    auto* PC = GEngine->GetFirstLocalPlayerController(GetWorld());
    if (!PC) return;
    if (bOrbital)
    {
        Lobby();
    }
    else
    {
        const auto* State = GetWorld()->GetGameState<ADreyGameState>();
        if (bEnded)
        {
            if (State && State->ReturnAt > 0 && Bed.IsValid())
            {
                const double Left = State->ReturnAt - State->GetServerWorldTimeSeconds();
                if (Left <= 2.5)
                {
                    Bed->FadeOut(FMath::Max(.05f, float(Left) - .15f), 0.f);
                    Bed.Reset();
                }
            }
            return;
        }
        const auto* Pawn = DreyAudio::ViewingPawn(PC);
        if (Combat.Gain > 0.f) CombatPlayhead += DeltaTime;
        if (Pawn) Shelter = DreyAudio::StationShelter(Pawn->GetActorLocation());
        if (State && (Pawn || State->Finished()))
            Mission(*State, Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector);
        Suit(bEnded ? nullptr : Cast<ADreyCharacter>(PC->GetPawn()));
        if (Pawn && !bEnded) Forest(Pawn->GetActorLocation(), DeltaTime);
    }
}

void UDreyAudioWorld::Suit(ADreyCharacter* Player)
{
    if (ListenerPawn.Get() != Player)
    {
        ListenerPawn = Player;
        bTorchOn = Player && Player->IsTorchOn();
    }
    if (Player && Player->IsTorchOn() != bTorchOn)
    {
        bTorchOn = Player->IsTorchOn();
        Play2D(Effects, TEXT("Switch"), .19f, bTorchOn ? 1.f : .79f);
    }
    const bool bLow = Player && Player->IsAlive() && Player->GetHealth() <= 25;
    if (bLow && !Breathing.IsValid())
    {
        Breathing = Create2D(Effects, TEXT("Breathing_Loop"));
        if (Breathing.IsValid())
        {
            Breathing->FadeIn(.6f, .21f);
            UE_LOG(LogDreyAudio, Verbose, TEXT("Critical breathing started"));
        }
    }
    else if (!bLow && Breathing.IsValid())
    {
        Breathing->FadeOut(.38f, 0.f);
        Breathing.Reset();
        UE_LOG(LogDreyAudio, Verbose, TEXT("Critical breathing stopped"));
    }
}

void UDreyAudioWorld::Lobby()
{
    auto* State = GetWorld()->GetGameState<AOrbitalGameState>();
    if (!State) return;

    if (State->Phase == EOrbitalPhase::Descent)
    {
        if (State->LandAt <= 0 || LandAt == State->LandAt) return;
        const float Offset = float(State->GetServerWorldTimeSeconds() - State->LandAt + State->DropSeconds);
        if (!bHatchLatched && Offset >= -.36f)
        {
            bHatchLatched = true;
            if (LobbyMusic.IsValid()) LobbyMusic->FadeOut(.40f, 0.f);
            LobbyMusic.Reset();
            if (Offset < 0.f) Play2D(Effects, TEXT("PodLatch"), .52f, 1.f, Offset + .36f);
        }
        if (Offset < 0.f) return;
        LandAt = State->LandAt;
        if (Offset < State->DropSeconds)
            Descent = Play2D(Effects, TEXT("Descent"), .68f, 1.f, Offset);
        UE_LOG(LogDreyAudio, Display, TEXT("Descent offset %.3f"), Offset);
        return;
    }

    if (Descent.IsValid()) Descent->Stop();
    LandAt = 0;
    bHatchLatched = false;
    if (!LobbyMusic.IsValid())
    {
        LobbyMusic = Create2D(Score, LobbyTrack);
        if (LobbyMusic.IsValid())
        {
            LobbyMusic->FadeIn(1.f, .30f);
            UE_LOG(LogDreyAudio, Display, TEXT("Lobby music %s"), *LobbyTrack.ToString());
        }
    }
}

void UDreyAudioWorld::Forest(const FVector& Listener, float DeltaTime)
{
    const double Now = GetWorld()->GetTimeSeconds();
    const bool bQuiet = Now < QuietUntil;
    const float Previous = Ambience;
    float Target = Now < SwarmUntil ? .70f : 1.f;
    if (Now < WarningUntil) Target = .52f;
    if (bQuiet) Target = .18f;
    Ambience = FMath::FInterpConstantTo(Ambience, Target, DeltaTime, Target < Ambience ? 3.42f : .61f);
    // Keep the distant rain independent of the lower, spatial stream beside the trail.
    const float WindGain = FMath::Lerp(.73f, .15f, Shelter) * Ambience;
    const float RainGain = FMath::Lerp(.27f, .095f, Shelter) * Ambience;
    if (!Bed.IsValid())
    {
        LastShelter = -1.f;
        Bed = Play2D(Environment, TEXT("Canopy_Loop"), WindGain, .89f);
        if (Bed.IsValid()) Bed->SetLowPassFilterEnabled(true);
    }
    if (!Rain.IsValid())
    {
        LastShelter = -1.f;
        Rain = Play2D(Environment, TEXT("Creek_Loop"), RainGain, 1.31f, 8.62f);
        if (Rain.IsValid())
        {
            Rain->SetHighPassFilterEnabled(true);
            Rain->SetLowPassFilterEnabled(true);
        }
    }
    if (Previous != Ambience || Shelter != LastShelter)
    {
        if (Bed.IsValid()) Bed->SetVolumeMultiplier(WindGain);
        if (Rain.IsValid()) Rain->SetVolumeMultiplier(RainGain);
        if (Wildlife.IsValid()) Wildlife->SetVolumeMultiplier(.13f * Ambience * (1.f - .95f * Shelter));
        if (Creek.IsValid()) Creek->SetVolumeMultiplier(.50f * Ambience);
    }
    if (Shelter != LastShelter)
    {
        // The steel roof takes the upper edge off the rain, leaving a softer patter overhead.
        if (Bed.IsValid()) Bed->SetLowPassFilterFrequency(FMath::Lerp(8400.f, 510.f, Shelter));
        if (Rain.IsValid())
        {
            Rain->SetHighPassFilterFrequency(FMath::Lerp(1550.f, 410.f, Shelter));
            Rain->SetLowPassFilterFrequency(FMath::Lerp(10200.f, 1360.f, Shelter));
        }
        LastShelter = Shelter;
    }

    if (Falls.IsValid())
    {
        const float Rush = (Now < CombatUntil || Now < SwarmUntil ? .19f : .49f) * Ambience;
        const float Gain = FMath::FInterpConstantTo(FallsGain, Rush, DeltaTime, Rush < FallsGain ? 2.8f : .44f);
        if (Gain != FallsGain) Falls->SetVolumeMultiplier(Gain);
        FallsGain = Gain;
    }

    if (Now < NextMovement) return;
    NextMovement = Now + .05;
    Footsteps(Listener);
    CreatureFootsteps(Listener, Now);

    const FVector Water = DreyAudio::WaterPoint(Listener);
    const double Distance = FVector::Dist(Listener, Water);
    if (Distance < 5700 && !Creek.IsValid())
    {
        Creek = PlayAt(Environment, Wave(TEXT("Creek_Loop")), Water, .50f * Ambience, .91f, 0.f, Yard);
    }
    if (Creek.IsValid())
    {
        if (Distance > 6200)
        {
            Creek->Stop();
            Creek.Reset();
        }
        else Creek->SetWorldLocation(Water);
    }

    // One source along the five curtains, halfway down to the plunge pool.
    const FVector Curtain(FMath::Clamp(Listener.X, 30300.0, 32700.0), -4020, 150);
    const double ToFalls = FVector::DistSquared(Listener, Curtain);
    if (!Falls.IsValid() && ToFalls < FMath::Square(4000.0))
    {
        FallsGain = .01f;
        Falls = PlayAt(Environment, Wave(TEXT("Creek_Loop")), Curtain, FallsGain, .62f, 5.4f, Spillway);
        if (Falls.IsValid())
        {
            Falls->SetLowPassFilterEnabled(true);
            Falls->SetLowPassFilterFrequency(1650.f);
        }
    }
    if (Falls.IsValid())
    {
        if (ToFalls > FMath::Square(4300.0))
        {
            Falls->Stop();
            Falls.Reset();
        }
        else Falls->SetWorldLocation(Curtain);
    }

    if (bQuiet || Now < CombatUntil || Now < ThreatUntil || Now < SwarmUntil || Shelter >= .5f) return;
    if (Now >= NextDrop)
    {
        const FVector Branch = Listener + FRotator(0, FMath::FRandRange(-180.f, 180.f), 0).Vector()
            * FMath::FRandRange(170.f, 650.f) + FVector(0, 0, FMath::FRandRange(-85.f, 320.f));
        WaterContact(Environment, Branch, .17f * Ambience * (1.f - Shelter), FMath::FRandRange(1.24f, 1.67f));
        NextDrop = Now + FMath::FRandRange(1.4f, 4.6f);
    }
    if (Now >= NextWildlife)
    {
        const FVector Tree = Listener + FRotator(0, FMath::FRandRange(-180.f, 180.f), 0).Vector()*1250
                                      + FVector(0, 0, 650);
        const bool bBird = Listener.X < 24000 && FMath::RandRange(0, 3) == 0;
        const FName Sound = bBird ? DreyAudio::Variant(TEXT("Birds")) : FName(TEXT("PineCreak"));
        Wildlife = PlayAt(Environment, Wave(Sound), Tree,
            .13f * Ambience * (1.f - .95f * Shelter), FMath::FRandRange(.72f, .92f), 0.f, Reveal);
        NextWildlife = Now + FMath::FRandRange(13.f, 24.f);
    }
}

void UDreyAudioWorld::WaterContact(USoundClass* Channel, FVector Position, float Gain, float Pitch)
{
    // Short water transients in Creek_Loop, starting just before each splash.
    static constexpr float Starts[] = {3.13f, 7.24f, 11.36f, 15.47f, 18.02f};
    const float Start = Starts[FMath::RandHelper(UE_ARRAY_COUNT(Starts))];
    if (auto* Drop = PlayAt(Channel, Wave(TEXT("Creek_Loop")), Position, Gain, Pitch, Start, Nearby, Steps))
    {
        Drop->SetHighPassFilterEnabled(true);
        Drop->SetHighPassFilterFrequency(720.f);
        Drop->FadeOut(.19f, 0.f);
    }
}

void UDreyAudioWorld::Roll(FVector Origin)
{
    if (!bBlackpine || bEnded) return;
    // The cosmetic callback carries the launch position. Ignore the rolling pawn's ground travel.
    ADreyCharacter* Roller = nullptr;
    double Nearest = FMath::Square(150.0);
    for (TActorIterator<ADreyCharacter> It(GetWorld()); It; ++It)
    {
        const double Distance = FVector::DistSquared(Origin, It->GetActorLocation());
        if (Distance < Nearest)
        {
            Roller = *It;
            Nearest = Distance;
        }
    }
    if (Roller)
    {
        FStride& Step = Strides.FindOrAdd(Roller);
        Step.RollingUntil = GetWorld()->GetTimeSeconds() + .5;
        Step.Last = Roller->GetCharacterMovement()->GetActorFeetLocation();
        Step.Distance = 0;
    }

    // The ground contact and kit movement finish within the roll.
    const bool bInside = DreyAudio::StationShelter(Origin) >= .5f;
    const float Gain = (Roller && Roller->IsLocallyControlled() ? .31f : .18f) * FMath::Max(.35f, Ambience);
    PlayAt(Effects, Wave(bInside ? TEXT("SteelStep_02") : TEXT("ForestStep_03")), Origin,
        Gain, 1.46f, 0.f, Nearby, Rolls);
    if (Roller)
        PlayAt(Effects, Wave(TEXT("Harness")), Roller->GetActorLocation(),
            Gain * .57f, .92f, 0.f, Nearby, Rolls, Roller);
}

void UDreyAudioWorld::Footsteps(const FVector& Listener)
{
    const double Now = GetWorld()->GetTimeSeconds();
    for (auto It = Strides.CreateIterator(); It; ++It)
        if (!It.Key().IsValid()) It.RemoveCurrent();

    for (TActorIterator<ADreyCharacter> It(GetWorld()); It; ++It)
    {
        ADreyCharacter* Player = *It;
        const FVector Feet = Player->GetCharacterMovement()->GetActorFeetLocation();
        if (!Player->IsAlive() || FVector::DistSquared(Listener, Feet) > FMath::Square(2200.0))
        {
            Strides.Remove(Player);
            continue;
        }

        FStride& Step = Strides.FindOrAdd(Player, FStride{Feet});
        const double Travel = FVector::Dist2D(Step.Last, Feet);
        Step.Last = Feet;
        if (Now < Step.RollingUntil || !Player->GetCharacterMovement()->IsMovingOnGround() || Travel > 150)
        {
            Step.Distance = 0;
            continue;
        }
        // A longer stride at 800 cm/s keeps sprint cadence near four contacts per second.
        const double Sprint = FMath::Clamp((Player->GetVelocity().Size2D() - 500.0) / 300.0, 0.0, 1.0);
        const double Length = FMath::Lerp(138.0, 192.0, Sprint);
        Step.Distance += Travel;
        if (Step.Distance < Length) continue;
        Step.Distance -= Length;
        const bool bLocal = Player->IsLocallyControlled();
        const float Gain = (bLocal ? .14f : .07f) * FMath::Max(Ambience, .35f)
            * (Now < WarningUntil ? .5f : 1.f) * (1.f + .18f * float(Sprint));
        const float Cover = DreyAudio::StationShelter(Feet);
        const TCHAR* Surface = Cover >= .5f ? TEXT("SteelStep") : TEXT("ForestStep");
        const FName Name(*FString::Printf(TEXT("%s_0%d"), Surface, Step.Index % 4 + 1));
        PlayAt(Effects, Wave(Name), Feet,
            Gain, FMath::FRandRange(.92f, 1.04f) + .08f * float(Sprint), 0.f, Nearby, Steps);
        // A sparse, short spray under the local boot. Keep the crew and swarm budgets unchanged.
        if (bLocal && Cover < .5f && Now >= QuietUntil && Now >= WarningUntil && Now >= SwarmUntil
            && FMath::FRand() < .28f + .2f * float(Sprint))
        {
            WaterContact(Effects, Feet, Gain * (1.f - Cover) * 1.25f, FMath::FRandRange(.91f, 1.22f));
        }
        if (++Step.Index % 3 == 0 && bLocal && Now >= WarningUntil)
            Play2D(Effects, TEXT("Harness"), .046f * Ambience, 1.f, 0.f, Steps);
    }
}

bool UDreyAudioWorld::FCreatureStride::Contact(const ACharacter& Animal, double StepCm, bool bFlying)
{
    const auto* Motion = Animal.GetCharacterMovement();
    const FVector Here = Animal.GetActorLocation();
    const double Moved = Last.IsSet() ? FVector::Dist2D(Last.GetValue(), Here) : 0.;
    Last = Here;
    const bool bWasAirborne = bAirborne;
    bAirborne = bFlying || Motion->IsFalling();
    if (bAirborne || !Motion->IsMovingOnGround() || Moved > 150.)
    {
        Travel = 0;
        return false;
    }
    if (bWasAirborne) return true;
    if (Moved < 1. || Animal.GetVelocity().SizeSquared2D() < 25.) return false;
    Travel += Moved;
    if (Travel < StepCm) return false;
    Travel = FMath::Fmod(Travel, StepCm);
    bFore = !bFore;
    return true;
}

void UDreyAudioWorld::CreatureFootsteps(const FVector& Listener, double Now)
{
    // Consume every contact, but allocate only the closest in each group per movement tick.
    const bool bQuiet = Now < QuietUntil;
    const float Duck = Now < WarningUntil ? .32f : Now < SwarmUntil ? .72f : 1.f;
    int32 NearbyHostiles = 0;
    double PawDistance = FMath::Square(4500.0);
    ADreyNibbler* Paw = nullptr;
    bool bLanding = false;
    bool bFore = false;
    for (auto It = Voices.CreateIterator(); It; ++It)
    {
        auto* Animal = It.Key().Get();
        if (!Animal)
        {
            It.RemoveCurrent();
            continue;
        }
        FVoice& Voice = It.Value();
        if (Voice.bInPack) ++NearbyHostiles;
        if (!Animal->IsHostile()) continue;

        bool bLand = Voice.Stride.bAirborne;
        if (Voice.Phase.IsSet() && Voice.Phase.GetValue() == EDreyNibblerPhase::Attack)
        {
            if (Voice.TouchdownAt <= 0 || Now < Voice.TouchdownAt) continue;
            bLand = Now - Voice.TouchdownAt < .15 && Animal->GetCharacterMovement()->IsMovingOnGround();
            Voice.TouchdownAt = 0;
            if (!bLand) continue;
        }
        // Two groups of paw contacts in a 300 ms bound at 625 cm/s.
        else if (!Voice.Stride.Contact(*Animal, Voice.Stride.bFore ? 54. : 133., Animal->IsBroodAirborne()))
            continue;

        const double D = FVector::DistSquared(Listener, Animal->GetActorLocation());
        if (D >= PawDistance) continue;
        PawDistance = D;
        Paw = Animal;
        bLanding = bLand;
        bFore = Voice.Stride.bFore;
    }
    // Hold through brief gaps in a wave without reacting to distant squadmates.
    if (NearbyHostiles >= 4) CombatUntil = Now + 2.25;
    if (NearbyHostiles >= 12) SwarmUntil = Now + 3.0;
    if (Paw && !bQuiet && Now >= NextPaw)
    {
        NextPaw = Now + (Now < SwarmUntil ? .11 : .065);
        const FName Name = DreyAudio::Variant(TEXT("Paw"));
        const float Pitch = (bLanding ? .81f : bFore ? 1.09f : .96f) * FMath::FRandRange(.96f, 1.04f);
        const FVector Feet = Paw->GetCharacterMovement()->GetActorFeetLocation();
        if (auto* Tap = PlayAt(Effects, Wave(Name), Feet, (bLanding ? .48f : .43f) * Duck, Pitch, 0.f, PawRange, Paws))
        {
            Tap->SetHighPassFilterEnabled(true);
            Tap->SetHighPassFilterFrequency(bLanding ? 85.f : 240.f);
            Tap->FadeOut(bLanding ? .19f : .115f, 0.f);
        }
    }

    // Match HeavyVisualComponent's pursuit cycles. The biped plants twice per cycle.
    double ThudDistance = FMath::Square(5600.0);
    ADreyHeavy* Heavy = nullptr;
    bool bHeavyLanding = false;
    for (auto It = Heavies.CreateIterator(); It; ++It)
    {
        auto* Animal = It.Key().Get();
        if (!Animal)
        {
            It.RemoveCurrent();
            continue;
        }
        FHeavyVoice& Voice = It.Value();
        // The charge clips contain their own stamps. SpringLand owns the vault impact.
        if (Voice.bActing)
        {
            Voice.Stride = FCreatureStride{};
            continue;
        }
        const auto Kind = Animal->Kind;
        const double Cycle = Kind == EDreyHeavyKind::Springheel ? 90.625 :
            Kind == EDreyHeavyKind::Bulwark ? 75. : Kind == EDreyHeavyKind::Gallnut ? 39.51 : 106.;
        const bool bLand = Voice.Stride.bAirborne;
        if (!Voice.Stride.Contact(*Animal, Cycle * DreySize::HeavyScale(Kind))) continue;
        const double D = FVector::DistSquared(Listener, Animal->GetActorLocation());
        if (D >= ThudDistance) continue;
        ThudDistance = D;
        Heavy = Animal;
        bHeavyLanding = bLand;
    }
    if (!Heavy || bQuiet || Now < NextThud) return;
    NextThud = Now + .12;
    const FVector Feet = Heavy->GetCharacterMovement()->GetActorFeetLocation();
    const FName Name = DreyAudio::Variant(TEXT("Stomp"));
    auto Thump = [&](float Gain, float Pitch, float Fade)
    {
        Gain *= Duck * (bHeavyLanding ? 1.32f : 1.f);
        Pitch *= FMath::FRandRange(.94f, 1.06f);
        if (auto* Hit = PlayAt(Effects, Wave(Name), Feet, Gain, Pitch, 0.f, ThudRange, Thuds))
        {
            Hit->SetLowPassFilterEnabled(true);
            Hit->SetLowPassFilterFrequency(1600.f);
            Hit->FadeOut(Fade, 0.f);
        }
    };
    switch (Heavy->Kind)
    {
    case EDreyHeavyKind::Springheel: Thump(.27f, 1.31f, .17f); break;
    case EDreyHeavyKind::Bulwark:    Thump(.37f, .88f, .30f); break;
    case EDreyHeavyKind::Gallnut:    Thump(.32f, 1.06f, .24f); break;
    case EDreyHeavyKind::Matriarch:  Thump(.46f, .67f, .40f); break;
    }
}

void UDreyAudioWorld::UpdateCall(ADreyNibbler* Subject, EDreyNibblerPhase Phase, float Elapsed)
{
    using PhaseType = EDreyNibblerPhase;
    if (!bBlackpine || bEnded) return;
    const auto* Listener = DreyAudio::ViewingPawn(GEngine->GetFirstLocalPlayerController(GetWorld()));
    if (!Listener) return;

    const FVector Position = Subject->GetActorLocation();
    const double Distance = FVector::Dist(Listener->GetActorLocation(), Position);
    const double Now = GetWorld()->GetTimeSeconds();
    const bool bTrailForage = Phase == PhaseType::Forage && Position.X > 3000;
    FVoice& Voice = Voices.FindOrAdd(Subject);
    const bool bChanged = !Voice.Phase.IsSet() || Voice.Phase.GetValue() != Phase;
    const bool bFirstLeap = Phase == PhaseType::Attack && Voice.Phase.IsSet()
        && Voice.Phase.GetValue() == PhaseType::Turn;
    if (bChanged)
    {
        if (Voice.Call.IsValid()) Voice.Call->FadeOut(.04f, 0.f);
        Voice = FVoice{};
        Voice.Phase = Phase;
        // Attack lifts the mesh only. The capsule keeps moving along the ground.
        if (Phase == PhaseType::Attack && Elapsed < .49f)
            Voice.TouchdownAt = Now + .49 - Elapsed;
        Voice.NextCall = Elapsed + FMath::FRandRange(.06f, .74f);
        if (bTrailForage)
            Voice.NextCall = Elapsed + FMath::Clamp(float((Distance - 3150) / 500), .05f, 2.45f);
    }

    Voice.bInPack = Subject->IsHostile() && Distance < 2200;
    if (Distance > 4500) return;
    // A trail subject appears up to 44 m away. Its warning must carry farther than the hollow chatter.
    auto Speak = [&](FName Name, float Gain, float Offset, bool bPriority = false) -> UAudioComponent*
    {
        USoundWave* Sound = Wave(Name);
        if (!Sound || Offset >= Sound->GetDuration()) return nullptr;
        // The mill pack turns together. Avoid stacking identical waveforms at the same offset.
        if (bPriority && (Phase == PhaseType::Turn || bFirstLeap))
        {
            double& Next = NextTurnCue.FindOrAdd(Name);
            if (Now < Next) return nullptr;
            Next = Now + .10;
        }
        USoundConcurrency* Group = Phase == PhaseType::Attack ? Pounces.Get() : Calls.Get();
        auto* Audio = PlayAt(Effects, Sound, Subject->GetActorLocation(),
            Gain, 1.f, Offset, (bPriority || bTrailForage) ? Reveal.Get() : Nearby.Get(), bPriority ? nullptr : Group, Subject);
        if (bPriority)
            UE_LOG(LogDreyAudio, Display, TEXT("%s %s phase=%.3f offset=%.3f played=%d"),
                *Subject->GetName(), *Name.ToString(), Elapsed, Offset, Audio != nullptr);
        return Audio;
    };

    // The director can release fewer than five. Each airborne Chase owns its own pop.
    if (Subject->IsBroodAirborne())
    {
        if (!Voice.bLaunched && Now >= QuietUntil)
        {
            Voice.bLaunched = true;
            Voice.Call = Speak(TEXT("BroodLaunch"), .43f, Elapsed, true);
        }
        return;
    }

    if (Phase == PhaseType::Turn)
    {
        // Leave the envelope on this listener, never on the shared world state.
        if (Distance < 3900 && Elapsed < 4.4f)
        {
            if (Now >= QuietUntil)
            {
                for (auto& Pair : Voices)
                    if (Pair.Value.Call.IsValid()) Pair.Value.Call->FadeOut(.08f, 0.f);
            }
            QuietUntil = FMath::Max(QuietUntil, Now + 4.4 - Elapsed);
        }

        auto At = [&](float Start, bool& bPlayed, FName Name, float Gain)
        {
            if (!bPlayed && Elapsed >= Start)
            {
                bPlayed = true;
                Speak(Name, Gain, Elapsed - Start, true);
            }
        };
        At(DreyTurn::Stare, Voice.bCracked, TEXT("TurnCracks"), .85f);
        At(2.4f, Voice.bRattled, TEXT("TurnRattle"), .45f);
        At(3.38f, Voice.bInhaled, TEXT("TurnBreath"), .36f);
        return;
    }

    if (Distance > 2200 && !bFirstLeap && !bTrailForage) return;
    if (Voice.bInPack)
    {
        ThreatUntil = Now + 2.5;
        if (Phase == PhaseType::Attack || Distance < 800) CombatUntil = Now + 2.25;
    }

    // Throttle before allocating components. A missed bite never plays later as a fresh attack.
    const bool bWarning = Now < WarningUntil;
    if (Phase == PhaseType::Attack)
    {
        if (Voice.bLaunched || Elapsed >= DreyTurn::Attack) return;
        Voice.bLaunched = true;
        if (bFirstLeap)
        {
            Voice.Call = Speak(TEXT("Bite_01"), .65f, Elapsed, true);
        }
        else if (Now >= QuietUntil && Now >= NextPounce)
        {
            NextPounce = Now + (bWarning ? .42 : .24);
            Voice.Call = Speak(DreyAudio::Variant(TEXT("Bite")), bWarning ? .105f : .24f, Elapsed);
        }
    }
    else if (Phase == PhaseType::Flee)
    {
        if (bChanged && Now >= QuietUntil) Voice.Call = Speak(TEXT("Flee"), .32f, Elapsed);
    }
    else if (Elapsed >= Voice.NextCall && Now >= QuietUntil)
    {
        Voice.NextCall = Elapsed + FMath::FRandRange(2.1f, 4.3f);
        if (bWarning) return;
        if (Phase == PhaseType::Chase)
        {
            if (Now < NextRattle) return;
            NextRattle = Now + (Now < SwarmUntil ? .44 : .76);
            Voice.Call = Speak(DreyAudio::Variant(TEXT("Rattle")), .18f, 0.f);
        }
        else
        {
            const TCHAR* Type = (bTrailForage || FMath::RandBool()) ? TEXT("Chitter") : TEXT("Forage");
            Voice.Call = Speak(DreyAudio::Variant(Type), bTrailForage ? .18f : .14f, 0.f);
        }
    }
}

void UDreyAudioWorld::MillWarning(FVector Origin, float Elapsed)
{
    if (!bBlackpine || bEnded || bWarned) return;
    bWarned = true;
    if (Elapsed < 1.5f && GetWorld()->GetTimeSeconds() >= QuietUntil)
        PlayAt(Effects, Wave(TEXT("StackWarning")), Origin, .71f, 1.f, Elapsed, Yard);
}

void UDreyAudioWorld::Shot(FVector Origin, EDreyLoadout Loadout, bool bHit, bool bCritical)
{
    if (!bBlackpine || bEnded) return;
    const TCHAR* Prefix;
    float Gain;
    switch (Loadout)
    {
        case EDreyLoadout::Lead:  Prefix = TEXT("Lead");  Gain = .54f; break;
        case EDreyLoadout::Scout: Prefix = TEXT("Scout"); Gain = .68f; break;
        case EDreyLoadout::Heavy: Prefix = TEXT("Heavy"); Gain = .47f; break;
        case EDreyLoadout::Medic: Prefix = TEXT("Medic"); Gain = .50f; break;
        default: return;
    }

    const double Now = GetWorld()->GetTimeSeconds();
    const float Duck = Now < QuietUntil ? .25f : Now < WarningUntil ? .42f : 1.f;
    // Keep the listener's immediate vicinity punchy without stacking four full-level reports.
    const auto* Listener = DreyAudio::ViewingPawn(GEngine->GetFirstLocalPlayerController(GetWorld()));
    if (Listener && FVector::DistSquared(Listener->GetActorLocation(), Origin) > FMath::Square(215.0))
        Gain *= .55f;
    PlayAt(Effects, Wave(DreyAudio::Variant(Prefix)), Origin, Gain * Duck, FMath::FRandRange(.963f, 1.037f),
        0.f, Nearby, Shots);

    // A rapid string of body hits leaves room for the next critical. No remote confirmations.
    if (bCritical || (bHit && Now >= NextHit))
    {
        NextHit = Now + (bCritical ? .16 : .105);
        Play2D(Effects, bCritical ? TEXT("Critical") : TEXT("Hit"), (bCritical ? .43f : .32f) * Duck,
            1.f, 0.f, Confirmations);
    }
}

void UDreyAudioWorld::Reload(FVector Origin, EDreyLoadout Kit, bool bComplete)
{
    if (!bBlackpine || bEnded) return;
    const double Now = GetWorld()->GetTimeSeconds();
    const float Duck = Now < QuietUntil ? .25f : Now < WarningUntil ? .42f : 1.f;
    // The server only confirms completed actions. Scout can start the next
    // cycle on that same frame, so give each confirmation just one sound.
    FName Name;
    float Gain = bComplete ? .56f : .45f;
    switch (Kit)
    {
    case EDreyLoadout::Lead:  Name = bComplete ? TEXT("LockLead") : TEXT("ReloadLead"); break;
    case EDreyLoadout::Heavy: Name = bComplete ? TEXT("LockHeavy") : TEXT("ReloadHeavy"); break;
    case EDreyLoadout::Medic: Name = bComplete ? TEXT("LockMedic") : TEXT("ReloadMedic"); break;
    case EDreyLoadout::Scout:
        if (!bComplete) return;
        Name = TEXT("LockScout");
        Gain = .46f;
        break;
    default: return;
    }
    PlayAt(Effects, Wave(Name), Origin, Gain * Duck, FMath::FRandRange(.965f, 1.035f), 0.f, Nearby, Reloads);
}

void UDreyAudioWorld::Hurt()
{
    if (!bBlackpine || bEnded) return;
    // Hit and critical confirmations can steal each other's voices, never the player's grunt.
    const FName Name = DreyAudio::Variant(TEXT("Hurt"));
    if (auto* Audio = Create2D(Effects, Name, .64f, FMath::FRandRange(.93f, 1.04f)))
    {
        Audio->bOverridePriority = true;
        Audio->Priority = 4.f;
        Audio->Play();
        UE_LOG(LogDreyAudio, VeryVerbose, TEXT("Local %s"), *Name.ToString());
    }
}

void UDreyAudioWorld::Heal(FVector Origin)
{
    if (!bBlackpine || bEnded) return;
    const double Now = GetWorld()->GetTimeSeconds();
    PlayAt(Effects, Wave(TEXT("Medkit")), Origin, Now < QuietUntil ? .18f : Now < WarningUntil ? .33f : .53f,
        1.f, 0.f, Nearby);
}

void UDreyAudioWorld::Pool(FVector Origin)
{
    if (!bBlackpine || bEnded) return;
    Pools.RemoveAll([](const TWeakObjectPtr<UAudioComponent>& PoolSound) { return !PoolSound.IsValid(); });
    // Fixed six-second splash and fizz. Pitch changes would move the end of the hazard.
    if (auto* Sound = PlayAt(Effects, Wave(TEXT("AcidPool")), Origin, .59f, 1.f, 0.f, Nearby, Acid))
        Pools.Add(Sound);
}

void UDreyAudioWorld::Pain(FVector Origin, bool bHeavy)
{
    const double Now = GetWorld()->GetTimeSeconds();
    if (!bBlackpine || bEnded || Now < QuietUntil || Now < WarningUntil || Now < NextPain) return;
    if (PlayAt(Effects, Wave(bHeavy ? TEXT("HeavyPain") : TEXT("PawPain")), Origin,
        bHeavy ? .40f : .29f, FMath::FRandRange(.88f, 1.13f), 0.f, Nearby, Calls))
        NextPain = Now + (bHeavy ? .84 : .34);
}

void UDreyAudioWorld::DeathCall(ACharacter* Creature)
{
    if (!bBlackpine || bEnded) return;
    const auto* Heavy = Cast<ADreyHeavy>(Creature);
    const FVector Origin = Creature->GetActorLocation();
    // Detach from the dying pawn so the final breath survives actor destruction.
    if (Heavy && Heavy->Kind == EDreyHeavyKind::Matriarch)
    {
        PlayAt(Effects, Wave(TEXT("QueenDeath")), Origin, .78f, 1.f, 0.f, Yard);
        WarningUntil = FMath::Max(WarningUntil, GetWorld()->GetTimeSeconds() + 2.5);
        return;
    }
    const double Now = GetWorld()->GetTimeSeconds();
    if (!Heavy && Now < NextYelp) return;
    const float Duck = Now < WarningUntil || Now < QuietUntil ? .35f : 1.f;
    if (PlayAt(Effects, Wave(Heavy ? TEXT("HeavyDeath") : TEXT("PawDeath")), Origin,
        (Heavy ? .52f : .30f) * Duck, FMath::FRandRange(.90f, 1.09f), 0.f, Heavy ? Reveal : Nearby, Calls))
        NextYelp = Now + .32;
}

void UDreyAudioWorld::Impact(FName Name, FVector Origin, float Gain)
{
    if (!bBlackpine || bEnded) return;
    const double Now = GetWorld()->GetTimeSeconds();
    if (Now < QuietUntil) Gain *= .32f;
    else if (Now < WarningUntil) Gain *= .52f;
    else if (Now < SwarmUntil) Gain *= .78f;
    PlayAt(Effects, Wave(Name), Origin, Gain, FMath::FRandRange(.96f, 1.04f), 0.f, Nearby, Impacts);
}

void UDreyAudioWorld::UpdateHeavy(ADreyHeavy* Subject, EDreyHeavyKind Kind, bool bActing, float Elapsed)
{
    if (!bBlackpine || bEnded) return;
    const auto* Listener = DreyAudio::ViewingPawn(GEngine->GetFirstLocalPlayerController(GetWorld()));
    if (!Listener) return;

    FHeavyVoice& Voice = Heavies.FindOrAdd(Subject);
    const bool bQueen = Kind == EDreyHeavyKind::Matriarch;
    const EDreyQueenAction QueenAction = bQueen && bActing ? Subject->GetQueenAction() : EDreyQueenAction::None;
    const FVector Position = Subject->GetActorLocation();
    const double Distance = FVector::Dist(Listener->GetActorLocation(), Position);
    const double Now = GetWorld()->GetTimeSeconds();
    const bool bAudible = Distance <= (bQueen ? 6000 : 4200) && Now >= QuietUntil;
    // A charge can end at a wall. Elapsed then measures time since the stop.
    if (Voice.bActing && !bActing && (bQueen || Kind == EDreyHeavyKind::Bulwark))
    {
        if (Voice.Call.IsValid()) Voice.Call->FadeOut(.045f, 0.f);
        const bool bRushed = bQueen ? Voice.QueenAction == EDreyQueenAction::Charge &&
            Voice.LastElapsed >= DreyQueen::ChargeStart : Voice.NextCue == 2;
        if (bRushed && bAudible)
        {
            const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
            USoundWave* Stop = Wave(bQueen ? TEXT("QueenHalt") : TEXT("BulwarkStop"));
            if (Game && !Game->Finished() && Stop && Elapsed < Stop->GetDuration())
                Voice.Call = PlayAt(Effects, Stop, Position, bQueen ? .70f : .66f, 1.f, Elapsed,
                    bQueen ? Yard.Get() : Nearby.Get(), bQueen ? nullptr : HeavyCalls.Get());
        }
    }

    // A late observer may miss the intervening pursuit. Ignore small server clock corrections.
    if (!bActing || !Voice.bActing || Voice.QueenAction != QueenAction || Elapsed + .75f < Voice.LastElapsed)
        Voice.NextCue = 0;
    Voice.QueenAction = QueenAction;
    Voice.bActing = bActing;
    Voice.LastElapsed = Elapsed;
    if (!bAudible) return;
    ThreatUntil = Now + 2.5;
    if (bActing || Distance < 2000) CombatUntil = Now + 2.25;
    if (!bActing) return;

    // Each stage has one mono source. Skip expired stages and seek on late replication.
    int32 Index = 0;
    auto At = [&](float Start, FName Name, float Gain, USoundAttenuation* Range, bool bFollow = true)
    {
        if (Index++ != Voice.NextCue || Elapsed < Start) return;
        ++Voice.NextCue;
        USoundWave* Sound = Wave(Name);
        const float Seek = Elapsed - Start;
        if (!Sound || Seek >= Sound->GetDuration()) return;
        // A closer rush must not evict a distant spit warning.
        USoundConcurrency* Group = Kind == EDreyHeavyKind::Springheel ? SpringheelCalls.Get() :
            Kind == EDreyHeavyKind::Gallnut ? GallnutCalls.Get() : HeavyCalls.Get();
        if (Voice.Call.IsValid()) Voice.Call->FadeOut(.035f, 0.f);
        Voice.Call = PlayAt(Effects, Sound, Position, Gain, 1.f, Seek, Range,
            bQueen ? nullptr : Group, bFollow ? Subject : nullptr);
        UE_LOG(LogDreyAudio, Verbose, TEXT("%s %s start=%.3f action=%.3f seek=%.3f played=%d"),
            *Subject->GetName(), *Name.ToString(), Start, Elapsed, Seek, Voice.Call.IsValid());
    };

    float Strike = 0.f;
    switch (Kind)
    {
        case EDreyHeavyKind::Springheel:
            Strike = DreySpring::Landing;
            At(0.f, TEXT("SpringCry"), .74f, Reveal); // Second yelp at +.215 in the wave.
            At(DreySpring::Takeoff, TEXT("SpringFlight"), .68f, Reveal);
            At(DreySpring::Landing, TEXT("SpringLand"), .75f, Nearby, false);
            break;
        case EDreyHeavyKind::Bulwark:
            Strike = 3.11f;
            At(0.f, TEXT("BulwarkCall"), .76f, Reveal);
            At(1.61f, TEXT("BulwarkRush"), .62f, Nearby);
            break;
        case EDreyHeavyKind::Gallnut:
            Strike = 1.79f;
            At(0.f, TEXT("GallnutCall"), .80f, Reveal);
            At(1.12f, TEXT("GallnutCast"), .70f, Reveal);
            break; // PlayAcid supplies the landing point at +1.79.
        case EDreyHeavyKind::Matriarch:
            // Each wave carries the full action so its impact stays locked to the warning.
            switch (QueenAction)
            {
                case EDreyQueenAction::Swipe:
                    Strike = DreyQueen::SwipeHit;
                    At(0.f, TEXT("QueenSwipe"), .79f, Yard);
                    break;
                case EDreyQueenAction::Brood:
                    Strike = DreyQueen::BroodStart + 4 * DreyQueen::BroodInterval;
                    At(0.f, TEXT("QueenBrood"), .76f, Yard);
                    break;
                case EDreyQueenAction::Charge:
                    Strike = DreyQueen::ChargeEnd;
                    At(0.f, TEXT("QueenCharge"), .81f, Yard);
                    break;
                case EDreyQueenAction::None:
                    return;
            }
            break;
    }

    // Refresh during the action so an interrupted charge releases the mix promptly.
    // Cover the full 32 m spit range, including a little elevation and player movement.
    const double WarningRange = Kind == EDreyHeavyKind::Gallnut ? 3500 : bQueen ? 3000 : 2200;
    if (Distance <= WarningRange && Elapsed <= Strike)
    {
        if (Now >= WarningUntil)
        {
            for (auto& Pair : Voices)
                if (Pair.Value.Call.IsValid()) Pair.Value.Call->AdjustVolume(.065f, .35f);
        }
        WarningUntil = FMath::Max(WarningUntil, Now + .15);
    }
}

void UDreyAudioWorld::StopMusic(float Fade)
{
    for (FStem* Stem : {&Explore, &Tension, &Combat, &Extraction})
    {
        if (Stem->Sound.IsValid())
        {
            if (Fade > 0.f) Stem->Sound->FadeOut(Fade, 0.f);
            else Stem->Sound->Stop();
        }
        *Stem = FStem{};
    }
}

void UDreyAudioWorld::Mission(const ADreyGameState& State, const FVector& Listener)
{
    if (State.Finished())
    {
        bEnded = true;
        StopMusic(.65f);
        for (auto Layer : {Bed, Creek, Falls, Wildlife, Turbine, Alarm, ApproachCall})
            if (Layer.IsValid()) Layer->FadeOut(.65f, 0.f);
        if (Rain.IsValid()) Rain->FadeOut(1.6f, 0.f);
        for (auto& Pair : Voices)
            if (Pair.Value.Call.IsValid()) Pair.Value.Call->FadeOut(.2f, 0.f);
        for (auto& Pair : Heavies)
        {
            if (Pair.Value.Call.IsValid()) Pair.Value.Call->FadeOut(.2f, 0.f);
        }
        for (auto PoolSound : Pools)
            if (PoolSound.IsValid()) PoolSound->FadeOut(.35f, 0.f);
        Pools.Reset();
        if (State.bExtracted)
            Play2D(Effects, TEXT("PodLatch"), .24f);
        Play2D(Effects, State.bExtracted ? TEXT("Ready") : TEXT("Unready"),
            .25f, State.bExtracted ? .87f : .51f);

        // One slow pass through the bay air under the flight log. Tick fades it against ReturnAt.
        Bed = Create2D(Environment, TEXT("Bay_Loop"), 1.f, State.bExtracted ? .74f : .64f);
        if (Bed.IsValid())
        {
            Bed->FadeIn(1.35f, State.bExtracted ? .22f : .16f);
            Bed->SetLowPassFilterEnabled(true);
            Bed->SetLowPassFilterFrequency(State.bExtracted ? 1250.f : 690.f);
        }
        UE_LOG(LogDreyAudio, Display, TEXT("Mission end extracted=%d"), State.bExtracted);
        return;
    }

    const double Now = GetWorld()->GetTimeSeconds();
    const bool bQuiet = Now < QuietUntil;
    const bool bDocked = State.DockedAt > 0;
    const double Remaining = State.SecondsLeft();
    const bool bArrived = bDocked && (bBoarding || Remaining <= 0);
    const bool bBonus = State.MatriarchBonus == EDreyBonus::Complete;
    const FVector RelayA = State.LocationOf(EDreyGoal::RelayA);
    const FVector RelayB = State.LocationOf(EDreyGoal::RelayB);
    const FVector Pad = State.LocationOf(EDreyGoal::Beacon);
    const FVector Shuttle = State.LocationOf(EDreyGoal::Shuttle);
    // LocationOf(Archive) follows a dropped core. The alarm stays at the original station.
    if (Station.IsZero() && State.DroppedCore.IsZero()) Station = State.LocationOf(EDreyGoal::Archive);

    auto Cue = [&](FName Name, const FVector& Point, float Gain, float Pitch)
    {
        if (Point.IsZero() || FVector::DistSquared(Point, Listener) > FMath::Square(4500.0)) return;
        auto* Sound = PlayAt(Effects, Wave(Name), Point, Gain, Pitch, 0.f, Reveal);
        UE_LOG(LogDreyAudio, Display, TEXT("Objective %s played=%d"), *Name.ToString(), Sound != nullptr);
    };

    // The first replicated snapshot restores continuous sound without replaying past interactions.
    if (bHaveSnapshot)
    {
        // A relay can turn while the mill pack mutates. Retain quieter tactile feedback.
        const float RelayGain = bQuiet ? .32f : .62f;
        const uint8 Raised = State.Relays & ~LastRelays;
        if (Raised & 1) Cue(TEXT("Relay"), RelayA, RelayGain, .93f);
        if (Raised & 2) Cue(TEXT("Relay"), RelayB, RelayGain, 1.08f);
        if (LastRelays && !State.Relays) Play2D(Effects, TEXT("Unready"), .36f, .72f);
    }
    if (bHaveSnapshot && !bQuiet)
    {
        if (State.bBridgeOpen && !bWasBridgeOpen)
        {
            Cue(TEXT("PodLatch"), FVector(29600, -2800, 600), .85f, .65f);
            Play2D(Effects, TEXT("Ready"), .25f, .86f);
        }
        if (!bDocked && State.bCoreTaken)
        {
            if (!bHadCore) Cue(TEXT("Select"), Station, .48f, .83f);
            else if (LastDrop.IsZero() && !State.DroppedCore.IsZero())
                Cue(TEXT("Unready"), State.DroppedCore, .42f, .75f);
            else if (!LastDrop.IsZero() && State.DroppedCore.IsZero())
                Cue(TEXT("Ready"), LastDrop, .42f, .92f);
        }
        if (bDocked && !bWasDocked && !bArrived) Cue(TEXT("PodLatch"), Pad, .73f, .83f);
        if (bArrived && !bBoarding) Cue(TEXT("Ready"), Shuttle, .66f, 1.12f);
        else if (bBonus && !bBonusComplete) Cue(TEXT("Select"), Pad, .34f, 1.26f);
    }
    bHaveSnapshot = true;
    LastRelays = State.Relays;
    bWasBridgeOpen = State.bBridgeOpen;
    bHadCore = State.bCoreTaken;
    LastDrop = State.DroppedCore;
    bWasDocked = bDocked;
    bBoarding = bArrived;
    bBonusComplete = bBonus;

    auto LocalLoop = [&](USoundClass* Channel, TWeakObjectPtr<UAudioComponent>& Layer, FName Name, const FVector& Point,
                         bool bEnabled, float Gain)
    {
        const double Range = FVector::Dist(Listener, Point);
        if (!bEnabled || bQuiet || Point.IsZero() || Range > 4200)
        {
            if (Layer.IsValid()) Layer->FadeOut(.24f, 0.f);
            Layer.Reset();
        }
        else if (Range < 3800 && !Layer.IsValid())
        {
            Layer = PlayAt(Channel, Wave(Name), Point, Gain, 1.f, 0.f, Reveal);
            UE_LOG(LogDreyAudio, Display, TEXT("Local loop %s played=%d"), *Name.ToString(), Layer.IsValid());
        }
    };
    LocalLoop(Environment, Turbine, TEXT("Turbine_Loop"), (RelayA + RelayB) * .5, State.Relays == 3 && !State.bBridgeOpen, .41f);
    LocalLoop(Effects, Alarm, TEXT("CoreAlarm_Loop"), Station, State.bCoreTaken && !bDocked, .31f);

    // Keep late trail witnesses silent even if the rest of the party is already holding the pad.
    if (bQuiet || Listener.X < 24000)
    {
        StopMusic(bQuiet ? .12f : .65f);
        return;
    }

    const bool bPad = bDocked && FVector::DistSquared(Listener, Shuttle) < FMath::Square(8500.0);
    // The roar comes from the south gap before the actor exists. Seek when
    // joining mid-call, and never replay it after a correction to server time.
    const double Defence = ADreyGameState::ExtractionDuration - Remaining;
    const double SinceRoar = Defence - (ADreyGameState::MatriarchArrival - 6.);
    if (bPad && !bHeardApproach && SinceRoar >= 0. && Defence < ADreyGameState::MatriarchArrival)
    {
        bHeardApproach = true;
        USoundWave* Call = Wave(TEXT("QueenApproach"));
        if (Call && SinceRoar < Call->GetDuration())
        {
            ApproachCall = PlayAt(Effects, Call, FVector(62000, 9900, 1100), .83f, 1.f, float(SinceRoar), Approach);
            WarningUntil = FMath::Max(WarningUntil, Now + 3.2 - SinceRoar);
            UE_LOG(LogDreyAudio, Display, TEXT("QueenApproach dock +%.2f played=%d"), Defence, ApproachCall.IsValid());
        }
    }
    const bool bSwarm = Now < SwarmUntil;
    const bool bFighting = Now < CombatUntil || bSwarm;
    const bool bCarrying = State.bCoreTaken && !bDocked;
    const bool bTense = Now < ThreatUntil || bCarrying || bFighting;
    const bool bWarning = Now < WarningUntil;
    const float Fade = bWarning ? .08f : .625f;
    auto Mix = [&](FStem& Stem, FName Name, float Gain, double Playhead)
    {
        if (bWarning) Gain *= .54f;
        if (Stem.Gain == Gain && (Gain == 0.f || Stem.Sound.IsValid())) return;
        if (Gain == 0.f)
        {
            if (Stem.Sound.IsValid()) Stem.Sound->FadeOut(1.25f, 0.f);
        }
        else if (Stem.Gain > 0.f && Stem.Sound.IsValid())
        {
            Stem.Sound->AdjustVolume(Fade, Gain);
        }
        else if (const USoundWave* Track = Wave(Name))
        {
            if (Stem.Sound.IsValid()) Stem.Sound->Stop();
            Stem.Sound = Create2D(Score, Name);
            // GetDuration() returns indefinite playback for looping waves.
            const float Offset = FMath::Fmod(Playhead, double(Track->Duration));
            if (Stem.Sound.IsValid()) Stem.Sound->FadeIn(.625f, Gain, Offset);
            UE_LOG(LogDreyAudio, Display, TEXT("Score %s gain=%.2f offset=%.3f"), *Name.ToString(), Gain, Offset);
        }
        Stem.Gain = Gain;
    };

    // Keep the same Suno playhead across quiet waves and the escape with the core.
    // Leave the trail reveal silent and the station approach to the synced ambient pair.
    const bool bMillDefence = State.Relays == 3 && !State.bBridgeOpen;
    if (bFighting) CombatMusicUntil = Now + 12.;
    const bool bRock = !bPad && (Now < CombatMusicUntil || bMillDefence || bCarrying);
    const bool bAmbient = !bPad && !bRock;
    const bool bArchive = Shelter >= .5f && !State.bCoreTaken;
    const double Clock = State.GetServerWorldTimeSeconds();
    Mix(Explore, TEXT("Explore_Loop"), bAmbient ? (bArchive ? .12f : .18f) : 0.f, Clock);
    const float Pulse = bCarrying ? .32f : bTense ? .22f : bArchive ? .14f : 0.f;
    Mix(Tension, TEXT("Tension_Loop"), bAmbient ? Pulse : 0.f, Clock);
    const float Drive = bSwarm ? .40f : bFighting ? .31f : bMillDefence ? .23f : .16f;
    Mix(Combat, CombatTrack, bRock ? Drive : 0.f, CombatPlayhead);

    // Join at the elapsed defence time even when arriving late at Freight Pad.
    float Finale = Defence >= 27. ? .34f : .28f;
    if (State.MatriarchBonus != EDreyBonus::Hidden) Finale = .41f;
    if (Remaining <= 17) Finale = .48f;
    if (bArrived) Finale = .14f;
    Mix(Extraction, ExtractionTrack, bPad ? Finale : 0.f, FMath::Max(0., Clock - State.DockedAt));
}

#if WITH_EDITOR
// Record the offline game submix only. Never touch the user's live output device.
void UDreyAudioWorld::SetCapture(bool bStart)
{
    if (bCapturing == bStart) return;
    FAudioDevice* Device = GetWorld()->GetAudioDeviceRaw();
    if (!Device || !Device->IsNonRealtime())
    {
        UE_LOG(LogDreyAudio, Warning, TEXT("Audio capture requires -NonRealtimeAudio or -DeterministicAudio"));
        return;
    }
    bCapturing = bStart;
    if (bStart)
    {
        Device->StartRecording(nullptr, 15.f);
        UE_LOG(LogDreyAudio, Display, TEXT("Recording offline game mix"));
        return;
    }

    float Channels = 0.f, Rate = 0.f;
    const auto& Samples = Device->StopRecording(nullptr, Channels, Rate);
    if (Samples.IsEmpty() || Channels < 1 || Rate < 1)
    {
        UE_LOG(LogDreyAudio, Warning, TEXT("Empty recording. Let the offline mixer tick between commands."));
        return;
    }

    TArray<int16> PCM;
    PCM.Reserve(Samples.Num());
    float Peak = 0.f;
    for (float Sample : Samples)
    {
        Peak = FMath::Max(Peak, FMath::Abs(Sample));
        PCM.Add(int16(FMath::RoundToInt(FMath::Clamp(Sample, -1.f, 1.f) * 32767.f)));
    }
    TArray<uint8> Data;
    SerializeWaveFile(Data, reinterpret_cast<const uint8*>(PCM.GetData()), PCM.Num() * sizeof(int16),
        int32(Channels), int32(Rate));
    const FString File = FPaths::ProjectSavedDir() / TEXT("Audio") / FString::Printf(
        TEXT("Mixer-%u-%s.wav"), FPlatformProcess::GetCurrentProcessId(), *FGuid::NewGuid().ToString());
    IFileManager::Get().MakeDirectory(*FPaths::GetPath(File), true);
    if (FFileHelper::SaveArrayToFile(Data, *File))
    {
        UE_LOG(LogDreyAudio, Display, TEXT("Offline mix %.3f s peak=%.5f %s"),
            Samples.Num() / (Channels * Rate), Peak, *FPaths::ConvertRelativePathToFull(File));
    }
    else
    {
        UE_LOG(LogDreyAudio, Error, TEXT("Cannot save %s"), *File);
    }
}

static FAutoConsoleCommandWithWorld DreyAudioStart(
    TEXT("Drey.AudioStart"), TEXT("Start an offline master submix capture"),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (auto* Mix = DreyAudio::Mixer(World)) Mix->SetCapture(true);
    }), ECVF_Cheat);

static FAutoConsoleCommandWithWorld DreyAudioStop(
    TEXT("Drey.AudioStop"), TEXT("Write offline submix to Saved/Audio"),
    FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* World)
    {
        if (auto* Mix = DreyAudio::Mixer(World)) Mix->SetCapture(false);
    }), ECVF_Cheat);
#endif
