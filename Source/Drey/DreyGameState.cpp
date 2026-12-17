#include "DreyGameState.h"
#include "DreyPlayerState.h"
#include "DreyAcidPool.h"
#include "Orbital/DreyCrewComponent.h"

#include "Audio/DreyAudio.h"
#include "Components/DecalComponent.h"
#include "DreyCharacter.h"
#include "Engine/StaticMesh.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "UObject/ConstructorHelpers.h"

ADreyGameState::ADreyGameState()
{
    // AInfo hides all its components by default, including the client-side recovery visuals.
    SetHidden(false);
    PrimaryActorTick.bCanEverTick = true;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Drum(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Light(TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
    Box = Cube.Object;
    Cylinder = Drum.Object;
    Emissive = Light.Object;
}

void ADreyGameState::BeginPlay()
{
    Super::BeginPlay();
    MissionStarted = GetServerWorldTimeSeconds();
    const FName GoalTags[] = { TEXT("Blackpine.Relay_A"), TEXT("Blackpine.Relay_B"),
        TEXT("Blackpine.ArchiveCore"), TEXT("Blackpine.Beacon"), TEXT("Blackpine.Shuttle") };
    for (TActorIterator<ATargetPoint> It(GetWorld()); It; ++It)
    {
        for (int32 I = 0; I < UE_ARRAY_COUNT(GoalTags); ++I)
        {
            if (It->ActorHasTag(GoalTags[I]))
            {
                Markers.Add(static_cast<EDreyGoal>(I), It->GetActorLocation());
            }
        }
    }
    CreateSpillway();
    if (GetNetMode() != NM_DedicatedServer)
    {
        // Cooked stateless emitters need Niagara's module templates registered before loading.
        Blood = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/CreatureDeath/NS_Blood.NS_Blood"));
        Headshot = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/CreatureDeath/NS_Headshot.NS_Headshot"));
        Rupture = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/CreatureDeath/NS_Rupture.NS_Rupture"));
        Gallnut = LoadObject<UNiagaraSystem>(nullptr, TEXT("/Game/Effects/CreatureDeath/NS_Gallnut.NS_Gallnut"));
        Spatter = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Effects/CreatureDeath/M_Spatter.M_Spatter"));
#if WITH_EDITOR
        // Warm spatter, streaks and acid on arrival to avoid first-use fallback materials.
        if (FApp::CanEverRender())
        {
            ADreyAcidPool::CacheEffectShaders();
            // Start these before the first creature appears, especially on direct editor map starts.
            for (const TCHAR* Path : {TEXT("/Game/Brood/Mutant/M_Mutant"), TEXT("/Game/Brood/Springheel/M_Springheel"),
                TEXT("/Game/Brood/Bulwark/M_Bulwark"), TEXT("/Game/Brood/Gallnut/M_Gallnut"),
                TEXT("/Game/Brood/Matriarch/M_Matriarch"), TEXT("/Game/Brood/Fur/M_GuardHair")})
            {
                if (auto* Material = LoadObject<UMaterialInterface>(nullptr, Path)) Material->CacheShaders();
            }
        }
#endif
        FindTrailLights();
        CreateRecoveryVisuals();
        CreateRain();
    }
    if (Markers.Num() != UE_ARRAY_COUNT(GoalTags))
    {
        UE_LOG(LogTemp, Error, TEXT("Blackpine needs five objective markers, found %d"), Markers.Num());
    }
}

void ADreyGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADreyGameState, Discovery);
    DOREPLIFETIME(ADreyGameState, Relays);
    DOREPLIFETIME(ADreyGameState, RelayExpiresAt);
    DOREPLIFETIME(ADreyGameState, BridgeStartedAt);
    DOREPLIFETIME(ADreyGameState, bBridgeOpen);
    DOREPLIFETIME(ADreyGameState, bCoreTaken);
    DOREPLIFETIME(ADreyGameState, Carrier);
    DOREPLIFETIME(ADreyGameState, DroppedCore);
    DOREPLIFETIME(ADreyGameState, DockedAt);
    DOREPLIFETIME(ADreyGameState, bExtracted);
    DOREPLIFETIME(ADreyGameState, bFailed);
    DOREPLIFETIME(ADreyGameState, MatriarchBonus);
    DOREPLIFETIME(ADreyGameState, FlightLog);
    DOREPLIFETIME(ADreyGameState, MissionSeconds);
    DOREPLIFETIME(ADreyGameState, ReturnAt);
}

void ADreyGameState::UpdateBonus(EDreyBonus Next)
{
    if (HasAuthority() && !Finished() &&
        ((Next == EDreyBonus::Active && MatriarchBonus == EDreyBonus::Hidden) ||
         (Next == EDreyBonus::Complete && MatriarchBonus == EDreyBonus::Active)))
    {
        MatriarchBonus = Next;
        ForceNetUpdate();
        UE_LOG(LogTemp, Display, TEXT("Drey Matriarch bonus %s"), Next == EDreyBonus::Active ? TEXT("active") : TEXT("complete"));
    }
}

double ADreyGameState::SecondsLeft() const
{
    return DockedAt > 0 ? FMath::Max(0.0, DockedAt + ExtractionDuration - GetServerWorldTimeSeconds()) : ExtractionDuration;
}

FVector ADreyGameState::LocationOf(EDreyGoal Goal) const
{
    if (Goal == EDreyGoal::Archive && !DroppedCore.IsZero())
    {
        return DroppedCore;
    }
    return Markers.FindRef(Goal);
}

// Called by the server's 10 Hz encounter tick. Approximate the default camera
// and limit sight through the fog. A passing crew member can't obscure a landmark.
void ADreyGameState::ObserveLandmarks(TConstArrayView<ADreyCharacter*> Crew)
{
    const auto InView = [&](FVector Point, double Range)
    {
        for (const ADreyCharacter* Player : Crew)
        {
            const FVector Eye = Player->GetPawnViewLocation();
            if (FVector::DistSquared(Eye, Point) > Range * Range) continue;
            const FVector View = Player->GetControlRotation().UnrotateVector(Point - Eye);
            if (View.X > 0 && FMath::Abs(View.Y) <= View.X * .9 && FMath::Abs(View.Z) <= View.X * .5 &&
                !GetWorld()->LineTraceTestByObjectType(Eye, Point, FCollisionObjectQueryParams(ECC_WorldStatic)))
                return true;
        }
        return false;
    };

    EDreyDiscovery Next = Discovery;
    if (Relays == 0 && Discovery < EDreyDiscovery::Controls)
    {
        if (Discovery == EDreyDiscovery::Bridge)
        {
            if (InView(LocationOf(EDreyGoal::RelayA), 800) || InView(LocationOf(EDreyGoal::RelayB), 800))
                Next = EDreyDiscovery::Controls;
        }
        else if (const AActor* Leaf = WestLeaf.Get())
        {
            const FTransform& Pose = Leaf->GetActorTransform();
            if (InView(Pose.TransformPosition(FVector(500, 0, 0)), 6000) ||
                InView(Pose.TransformPosition(FVector(1500, 0, 0)), 6000))
                Next = EDreyDiscovery::Bridge;
        }
    }
    else if (bBridgeOpen && !bCoreTaken && Discovery < EDreyDiscovery::Core)
    {
        if (InView(LocationOf(EDreyGoal::Archive), 1500))
            Next = EDreyDiscovery::Core;
        else if (Discovery < EDreyDiscovery::Station && Crew.ContainsByPredicate([](const ADreyCharacter* Player)
            { return DreyAudio::StationShelter(Player->GetActorLocation()) >= .5f; }))
            Next = EDreyDiscovery::Station;
    }
    else if (Carrier && DockedAt == 0 && Discovery < EDreyDiscovery::Pad &&
        (InView(LocationOf(EDreyGoal::Shuttle) + FVector(0, 0, 50), 5500) ||
         InView(LocationOf(EDreyGoal::Beacon) + FVector(0, 0, 250), 5500)))
    {
        Next = EDreyDiscovery::Pad;
    }

    if (Next != Discovery)
    {
        Discovery = Next;
        ForceNetUpdate();
        UE_LOG(LogTemp, Display, TEXT("Blackpine discovery: %s"), *UEnum::GetValueAsString(Next));
    }
}

EDreyGoal ADreyGameState::GoalFor(const ADreyCharacter* Player) const
{
    if (Finished() || !Player || !Player->IsAlive())
    {
        return EDreyGoal::None;
    }
    if (Relays != 3)
    {
        const bool bNearA = FVector::DistSquared(Player->GetActorLocation(), LocationOf(EDreyGoal::RelayA))
            < FVector::DistSquared(Player->GetActorLocation(), LocationOf(EDreyGoal::RelayB));
        return Relays == 2 || (!Relays && bNearA) ? EDreyGoal::RelayA : EDreyGoal::RelayB;
    }
    if (!bBridgeOpen)
    {
        return EDreyGoal::Bridge;
    }
    if (DockedAt > 0)
    {
        // The original dock time stays latched even if the core changes hands after landing.
        if (SecondsLeft() > 0 || Carrier) return EDreyGoal::Shuttle;
        return DroppedCore.IsZero() ? EDreyGoal::Beacon : EDreyGoal::Archive;
    }
    return Carrier ? EDreyGoal::Beacon : EDreyGoal::Archive;
}

bool ADreyGameState::InReach(const ADreyCharacter* Player, EDreyGoal Goal) const
{
    return Player && Markers.Contains(Goal) &&
        FVector::DistSquared(Player->GetActorLocation(), LocationOf(Goal)) <= 250 * 250 &&
        !GetWorld()->LineTraceTestByChannel(Player->GetPawnViewLocation(), LocationOf(Goal),
            ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(ObjectiveSight), false, Player));
}

void ADreyGameState::Interact(ADreyCharacter* Player)
{
    if (!HasAuthority())
    {
        return;
    }
    // Input can arrive after the deadline but before this frame's mission tick.
    ExpireRelay();
    const EDreyGoal Goal = GoalFor(Player);
    if (!InReach(Player, Goal))
    {
        return;
    }
    switch (Goal)
    {
    case EDreyGoal::RelayA:
    case EDreyGoal::RelayB:
    {
        const double Now = GetServerWorldTimeSeconds();
        // Using a switch also reveals the controls, even after a timeout.
        Discovery = EDreyDiscovery::Controls;
        Relays |= Goal == EDreyGoal::RelayA ? 1 : 2;
        if (Relays == 3)
        {
            BridgeStartedAt = Now;
            UE_LOG(LogTemp, Display, TEXT("Spillway lowering at %.2f"), Now);
        }
        else
        {
            const int32 Window = RelayWindow();
            RelayExpiresAt = Now + Window;
            UE_LOG(LogTemp, Display, TEXT("Spillway relay %d armed at %.2f, window %ds"), Relays, Now, Window);
        }
        break;
    }
    case EDreyGoal::Archive:
        Carrier = Player;
        bCoreTaken = true;
        DroppedCore = FVector::ZeroVector;
        break;
    case EDreyGoal::Beacon:
        if (DockedAt > 0)
        {
            Carrier = Player;
        }
        else
        {
            if (Carrier != Player) return;
            Carrier = nullptr;
            DockedAt = GetServerWorldTimeSeconds();
        }
        break;
    case EDreyGoal::Shuttle:
        if (Carrier == Player && SecondsLeft() <= 0)
        {
            Carrier = nullptr;
            Finish(true);
        }
        return;
    default:
        return;
    }
    ForceNetUpdate();
    UE_LOG(LogTemp, Display, TEXT("Drey objective user=%s relays=%d carrier=%s dock=%.2f"),
        *Player->GetName(), Relays, *GetNameSafe(Carrier), DockedAt);
}

void ADreyGameState::DropCore(ADreyCharacter* Player)
{
    if (HasAuthority() && Player && Carrier == Player)
    {
        Carrier = nullptr;
        DroppedCore = Player->GetActorLocation();
        ForceNetUpdate();
        UE_LOG(LogTemp, Display, TEXT("Drey core dropped %s"), *DroppedCore.ToString());
    }
}

FVector ADreyGameState::Checkpoint() const
{
    if (DockedAt > 0)
    {
        return FVector(61900, 6500, 820);
    }
    if (bCoreTaken)
    {
        return FVector(53700, -16400, 3720);
    }
    return RelayExpiresAt > 0 ? FVector(27000, -4100, 730) : FVector::ZeroVector;
}

void ADreyGameState::CheckCrew()
{
    if (!HasAuthority() || Finished())
    {
        return;
    }
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        const auto* Crew = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (Crew && Crew->GetController() && Crew->IsAlive())
        {
            return;
        }
    }
    // Preserve solo and full-squad checkpoint recovery until the final defence.
    if (DockedAt > 0)
    {
        Finish(false);
        return;
    }
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        auto* Crew = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (Crew && !Crew->IsAlive()) Crew->ScheduleCheckpoint();
    }
}

void ADreyGameState::Finish(bool bSuccess)
{
    if (Finished())
    {
        return;
    }
    constexpr float DebriefSeconds = 18.f;
    MissionSeconds = FMath::RoundToInt(GetServerWorldTimeSeconds() - MissionStarted);
    ReturnAt = GetServerWorldTimeSeconds() + DebriefSeconds;
    bExtracted = bSuccess;
    bFailed = !bSuccess;
    for (APlayerState* Player : PlayerArray)
    {
        if (auto* Stats = Cast<ADreyPlayerState>(Player))
        {
            if (Stats->IsOnlyASpectator())
            {
                continue;
            }
            auto& Row = FlightLog.AddDefaulted_GetRef();
            Row.Name = Stats->GetPlayerName().TrimStartAndEnd().ToUpper();
            // The NULL subsystem generates machine names with a random suffix.
            if (Row.Name.IsEmpty() || Row.Name == TEXT("PLAYER") || Row.Name.StartsWith(TEXT("DESKTOP-")) ||
                Row.Name.StartsWith(TEXT("LAPTOP-")) || Row.Name.StartsWith(TEXT("PLAYER-")))
            {
                const APawn* Pawn = Stats->GetPawn();
                const auto* Crew = Pawn ? Pawn->FindComponentByClass<UDreyCrewComponent>() : nullptr;
                const TCHAR* Suits[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
                Row.Name = Crew && uint32(Crew->GetSuitIndex()) < UE_ARRAY_COUNT(Suits)
                    ? FString(Suits[Crew->GetSuitIndex()]) : FString::Printf(TEXT("P%d"), FlightLog.Num());
            }
            Row.Kills = Stats->Kills;
            Row.Specials = Stats->SpecialKills;
            Row.Damage = Stats->MatriarchDamage;
            Stats->ForceNetUpdate();
            UE_LOG(LogTemp, Display, TEXT("Drey results player=%d kills=%d specials=%d matriarch=%d"),
                Stats->GetPlayerId(), Stats->Kills, Stats->SpecialKills, Stats->MatriarchDamage);
        }
    }
    ForceNetUpdate();
    UE_LOG(LogTemp, Display, TEXT("Drey mission %s after %.2fs"), bSuccess ? TEXT("extracted") : TEXT("lost"),
        GetServerWorldTimeSeconds() - DockedAt);
    FTimerHandle ReturnTimer;
    GetWorldTimerManager().SetTimer(ReturnTimer, this, &ADreyGameState::ReturnToLobby, DebriefSeconds, false);
}

void ADreyGameState::ReturnToLobby()
{
    if (!HasAuthority()) return;
    const FString URL = GetNetMode() == NM_Standalone ? TEXT("/Game/Orbital/Maps/L_Orbital")
        : TEXT("/Game/Orbital/Maps/L_Orbital?listen?SeamlessTravel");
    GetWorld()->ServerTravel(URL, true);
}

void ADreyGameState::PlayMillWarning_Implementation(FVector Origin, double Started)
{
    if (GetNetMode() != NM_DedicatedServer)
    {
        DreyAudio::PlayMillWarning(GetWorld(), Origin, FMath::Max(0.0, GetServerWorldTimeSeconds() - Started));
    }
}

void ADreyGameState::ShowWound(FVector Position, bool bGoo) const
{
    UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, bGoo ? Gallnut : Blood, Position,
        FRotator::ZeroRotator, FVector(.24), true, true, ENCPoolMethod::AutoRelease);
}

void ADreyGameState::PlayAcid_Implementation(FVector_NetQuantize Origin)
{
    if (GetNetMode() != NM_DedicatedServer)
    {
        DreyAudio::PlayAcid(GetWorld(), Origin);
        UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Gallnut, Origin, FRotator::ZeroRotator,
            FVector(0.55), true, true, ENCPoolMethod::AutoRelease);
    }
}

void ADreyGameState::PlayCreatureDeath_Implementation(FVector_NetQuantize Origin, bool bHeadshot, bool bGallnut)
{
    if (GetNetMode() == NM_DedicatedServer)
    {
        return;
    }

    UE_LOG(LogTemp, Verbose, TEXT("Drey death burst headshot=%d gallnut=%d"), bHeadshot, bGallnut);
    DreyAudio::PlayDeath(GetWorld(), Origin, bHeadshot, bGallnut);
    auto Spray = [this, Origin](UNiagaraSystem* System)
    {
        UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, System, Origin, FRotator::ZeroRotator,
            FVector::OneVector, true, true, ENCPoolMethod::AutoRelease);
    };
    if (bHeadshot)
    {
        Spray(Headshot);
        Spray(Rupture);
    }
    else if (!bGallnut)
    {
        Spray(Blood);
    }
    if (bGallnut)
    {
        Spray(Gallnut);
    }

    // Project onto the map only. A missing floor should never leave a floating stain.
    FHitResult Floor;
    if (!GetWorld()->LineTraceSingleByObjectType(Floor, Origin, Origin - FVector(0, 0, 650),
        FCollisionObjectQueryParams(ECC_WorldStatic)))
    {
        return;
    }

    const float Radius = bHeadshot ? 174.f : bGallnut ? 135.f : 92.f;
    FRotator Projection = (-Floor.ImpactNormal).Rotation();
    Projection.Roll = FMath::FRandRange(0.f, 360.f);
    UDecalComponent* Decal = UGameplayStatics::SpawnDecalAtLocation(this, Spatter,
        FVector(14.f, Radius, Radius), Floor.ImpactPoint, Projection);
    if (Decal)
    {
        if (bGallnut)
        {
            UMaterialInstanceDynamic* Slime = Decal->CreateDynamicMaterialInstance();
            Slime->SetVectorParameterValue(TEXT("Tint"), FLinearColor(0.18f, 0.55f, 0.005f));
            Slime->SetVectorParameterValue(TEXT("Glow"), FLinearColor(0.35f, 2.6f, 0.01f));
        }
        Decal->SetFadeOut(12.f, 6.f, false);
    }
}

#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs PreviewCreatureDeath(
    TEXT("Drey.PreviewDeath"),
    TEXT("Preview the death cue in front of the host. Optional flags: headshot gallnut"),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        ADreyGameState* State = World ? World->GetGameState<ADreyGameState>() : nullptr;
        APlayerController* Host = World ? World->GetFirstPlayerController() : nullptr;
        APawn* Pawn = Host ? Host->GetPawn() : nullptr;
        if (State && State->HasAuthority() && Pawn)
        {
            const FVector Location = Pawn->GetActorLocation() + Pawn->GetActorForwardVector() * 355.f
                + Pawn->GetActorRightVector() * 135.f;
            State->PlayCreatureDeath(Location, Args.Contains(TEXT("headshot")), Args.Contains(TEXT("gallnut")));
        }
    }), ECVF_Cheat);
#endif
