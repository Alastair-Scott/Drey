#include "OrbitalGameMode.h"

#include "DreyCrewComponent.h"
#include "../DreySteam.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerState.h"
#include "Misc/PackageName.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

namespace
{
    constexpr TCHAR MissionMap[] = TEXT("/Game/Blackpine/Maps/L_Blackpine");
}

AOrbitalGameState::AOrbitalGameState()
{
    Seats.SetNum(Capacity);
}

void AOrbitalGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AOrbitalGameState, Seats);
    DOREPLIFETIME(AOrbitalGameState, Phase);
    DOREPLIFETIME(AOrbitalGameState, LandAt);
    DOREPLIFETIME(AOrbitalGameState, LaunchError);
}

int32 AOrbitalGameState::CrewCount() const
{
    int32 Count = 0;
    for (const FOrbitalSeat& Seat : Seats)
    {
        Count += Seat.IsOccupied();
    }
    return Count;
}

bool AOrbitalGameState::CanLaunch() const
{
    return Phase == EOrbitalPhase::Bay && CrewCount() > 0 &&
        !Seats.ContainsByPredicate([](const FOrbitalSeat& Seat) { return Seat.IsOccupied() && !Seat.bReady; });
}

AOrbitalGameMode::AOrbitalGameMode()
{
    GameStateClass = AOrbitalGameState::StaticClass();
    PlayerControllerClass = AOrbitalController::StaticClass();
    DefaultPawnClass = nullptr;
}

FString AOrbitalGameMode::AdmissionError() const
{
    const auto* State = GetGameState<AOrbitalGameState>();
    if (State->Phase == EOrbitalPhase::Descent)
    {
        return TEXT("The crew has already launched.");
    }
    return State->CrewCount() >= State->Capacity ? TEXT("All four pods are occupied.") : TEXT("");
}

void AOrbitalGameMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId,
    FString& ErrorMessage)
{
    Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
    if (ErrorMessage.IsEmpty())
    {
        ErrorMessage = AdmissionError();
        if (ErrorMessage.IsEmpty())
            ErrorMessage = GetGameInstance()->GetSubsystem<UDreySteam>()->CheckPeer(Address, UniqueId, false);
    }
}

FString AOrbitalGameMode::InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId,
    const FString& Options, const FString& Portal)
{
    // PreLogin may have run before another connection filled the last pod.
    const FString Error = AdmissionError();
    return Error.IsEmpty() ? Super::InitNewPlayer(NewPlayerController, UniqueId, Options, Portal) : Error;
}

void AOrbitalGameMode::GenericPlayerInitialization(AController* NewPlayer)
{
    Super::GenericPlayerInitialization(NewPlayer);
    // Runs on first login and when the same connection returns from Blackpine.
    auto* PC = CastChecked<AOrbitalController>(NewPlayer);
    auto* State = GetGameState<AOrbitalGameState>();
    EDreyLoadout Loadout;
    PC->SeatIndex = GetGameInstance()->GetSubsystem<UDreyCrewManifest>()->Resolve(*PC, Loadout);
    FOrbitalSeat& Seat = State->Seats[PC->SeatIndex];
    Seat.Loadout = Loadout;
    Seat.Name = PC->GetPlayerState<APlayerState>()->GetPlayerName().TrimStartAndEnd();
    if (Seat.Name.IsEmpty())
    {
        Seat.Name = TEXT("Player");
    }
    Seat.bHost = PC->GetLocalPlayer() != nullptr;
    State->ForceNetUpdate();
    if (Seat.bHost) GetGameInstance()->GetSubsystem<UDreySteam>()->SetBoarding(true);
    PC->OrbitalStatus();
}

void AOrbitalGameMode::Logout(AController* Exiting)
{
    auto* State = GetGameState<AOrbitalGameState>();
    const auto* PC = Cast<AOrbitalController>(Exiting);
    if (State && PC && State->Seats.IsValidIndex(PC->SeatIndex))
    {
        State->Seats[PC->SeatIndex] = FOrbitalSeat();
        State->ForceNetUpdate();
    }
    Super::Logout(Exiting);
}

void AOrbitalGameMode::Launch(AOrbitalController* Requester)
{
    auto* State = GetGameState<AOrbitalGameState>();
    if (!Requester->GetLocalPlayer() || !State->CanLaunch())
    {
        return;
    }
    if (!FPackageName::DoesPackageExist(MissionMap))
    {
        State->LaunchError = TEXT("Blackpine map missing. Check the mission install.");
        UE_LOG(LogTemp, Error, TEXT("Orbital missing %s"), MissionMap);
        return;
    }

    auto* Steam = GetGameInstance()->GetSubsystem<UDreySteam>();
    if (Steam->Party() != UDreySteam::EParty::Solo && Steam->Party() != UDreySteam::EParty::Host) return;
    Steam->SetBoarding(false);
    State->LaunchError.Reset();
    State->Phase = EOrbitalPhase::Descent;
    const float Duration = State->BoardingSeconds + State->DropSeconds;
    State->LandAt = State->GetServerWorldTimeSeconds() + Duration;
    State->ForceNetUpdate();
    FTimerHandle Handle;
    GetWorldTimerManager().SetTimer(Handle, this, &AOrbitalGameMode::TravelToBlackpine, Duration);
    Requester->OrbitalStatus();
}

void AOrbitalGameMode::TravelToBlackpine()
{
    GetGameInstance()->GetSubsystem<UDreyCrewManifest>()->Capture(*GetWorld());
    FString URL = MissionMap;
    if (GetNetMode() == NM_ListenServer)
    {
        // Keep the existing Steam P2P listener alive during the map switch.
        URL += TEXT("?listen?SeamlessTravel");
    }
    UE_LOG(LogTemp, Display, TEXT("Orbital travel %s"), *URL);
    if (!GetWorld()->ServerTravel(URL, true))
    {
        auto* State = GetGameState<AOrbitalGameState>();
        GetGameInstance()->GetSubsystem<UDreySteam>()->SetBoarding(true);
        State->Phase = EOrbitalPhase::Bay;
        State->LaunchError = TEXT("Travel failed. Check the host log and retry.");
        State->ForceNetUpdate();
    }
}

void AOrbitalController::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(AOrbitalController, SeatIndex);
}

void AOrbitalController::OrbitalSelect()
{
    ServerSelectBlackpine();
}

void AOrbitalController::OrbitalReady()
{
    ServerToggleReady();
}

void AOrbitalController::OrbitalLaunch()
{
    ServerLaunch();
}

void AOrbitalController::OrbitalLoadout(int32 Number)
{
    if (Number >= 1 && Number <= AOrbitalGameState::Capacity)
    {
        ServerChooseLoadout(Number - 1);
    }
}

void AOrbitalController::OrbitalStatus()
{
    const auto* State = GetWorld()->GetGameState<AOrbitalGameState>();
    if (State)
    {
        FString Pods;
        FString Roles;
        for (const FOrbitalSeat& Seat : State->Seats)
        {
            if (!Roles.IsEmpty()) Roles += TEXT(",");
            Roles += Seat.IsOccupied() ? DreyKit::Role(Seat.Loadout) : TEXT("-");
            Pods += !Seat.IsOccupied() ? TEXT("-") : Seat.bReady ? TEXT("R") : TEXT("W");
        }
        UE_LOG(LogTemp, Display, TEXT("Orbital phase=%s crew=%d seat=%d pods=%s canLaunch=%d roles=%s"),
            *UEnum::GetValueAsString(State->Phase), State->CrewCount(), SeatIndex, *Pods, State->CanLaunch(), *Roles);
    }
}

void AOrbitalController::ServerSelectBlackpine_Implementation()
{
    auto* State = GetWorld()->GetGameState<AOrbitalGameState>();
    if (GetLocalPlayer() && State->Phase == EOrbitalPhase::Chart)
    {
        State->Phase = EOrbitalPhase::Bay;
        State->ForceNetUpdate();
        OrbitalStatus();
    }
}

void AOrbitalController::ServerToggleReady_Implementation()
{
    auto* State = GetWorld()->GetGameState<AOrbitalGameState>();
    if (State->Phase == EOrbitalPhase::Bay && State->Seats.IsValidIndex(SeatIndex))
    {
        auto& Seat = State->Seats[SeatIndex];
        Seat.bReady = !Seat.bReady;
        State->ForceNetUpdate();
        OrbitalStatus();
    }
}

void AOrbitalController::ServerChooseLoadout_Implementation(int32 Index)
{
    auto* State = GetWorld()->GetGameState<AOrbitalGameState>();
    if (State->Phase == EOrbitalPhase::Descent || !State->Seats.IsValidIndex(SeatIndex) ||
        Index < 0 || Index > int32(EDreyLoadout::Medic))
    {
        return;
    }
    FOrbitalSeat& Seat = State->Seats[SeatIndex];
    if (Seat.IsOccupied() && Seat.Loadout != EDreyLoadout(Index))
    {
        Seat.Loadout = EDreyLoadout(Index);
        Seat.bReady = false;
        State->ForceNetUpdate();
        OrbitalStatus();
    }
}

void AOrbitalController::ServerLaunch_Implementation()
{
    GetWorld()->GetAuthGameMode<AOrbitalGameMode>()->Launch(this);
}
