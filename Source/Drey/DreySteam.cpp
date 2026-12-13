#include "DreySteam.h"

#include "Orbital/OrbitalGameMode.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "Interfaces/OnlineExternalUIInterface.h"
#include "Kismet/GameplayStatics.h"
#include "OnlineSessionSettings.h"
#include "OnlineSubsystem.h"

THIRD_PARTY_INCLUDES_START
#include "steam/steam_api.h"
THIRD_PARTY_INCLUDES_END

namespace
{
    const FName DreyKey(TEXT("DREYBUILD"));
    // Bump on incompatible playtest releases. Spacewar and the engine build ID are shared.
    const FString DreyBuild(TEXT("blackpine-480-01"));
    const FName OrbitalMap(TEXT("/Game/Orbital/Maps/L_Orbital"));

    bool SteamDriver(const UWorld* World)
    {
        const UNetDriver* Driver = World ? World->GetNetDriver() : nullptr;
        return Driver && Driver->GetClass()->GetFName() == TEXT("SteamSocketsNetDriver");
    }

    CSteamID LobbyId(const FNamedOnlineSession* Session)
    {
        return CSteamID(Session ? FCString::Strtoui64(*Session->GetSessionIdStr(), nullptr, 10) : 0);
    }
}

void UDreySteam::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
    if (!OSS || OSS->GetSubsystemName() != TEXT("STEAM")) return;
    Sessions = OSS->GetSessionInterface();
    if (!Sessions) return;

    Sessions->OnSessionUserInviteAcceptedDelegates.AddUObject(this, &UDreySteam::Accepted);
    Sessions->OnCreateSessionCompleteDelegates.AddUObject(this, &UDreySteam::Created);
    Sessions->OnJoinSessionCompleteDelegates.AddUObject(this, &UDreySteam::Joined);
    Sessions->OnDestroySessionCompleteDelegates.AddUObject(this, &UDreySteam::Destroyed);
    GEngine->OnNetworkFailure().AddUObject(this, &UDreySteam::NetworkError);
    GEngine->OnTravelFailure().AddUObject(this, &UDreySteam::TravelError);
    FCoreUObjectDelegates::PostLoadMapWithWorld.AddUObject(this, &UDreySteam::Loaded);
    Watchdog = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UDreySteam::CheckTimeout), 1.f);
    UE_LOG(LogTemp, Display, TEXT("Drey Steam ready app=%s online=%d build=%s"), *OSS->GetAppId(), Online(), *DreyBuild);
}

void UDreySteam::Deinitialize()
{
    if (Sessions)
    {
        FTSTicker::GetCoreTicker().RemoveTicker(Watchdog);
        FCoreUObjectDelegates::PostLoadMapWithWorld.RemoveAll(this);
        GEngine->OnNetworkFailure().RemoveAll(this);
        GEngine->OnTravelFailure().RemoveAll(this);
        Sessions->OnSessionUserInviteAcceptedDelegates.RemoveAll(this);
        Sessions->OnCreateSessionCompleteDelegates.RemoveAll(this);
        Sessions->OnJoinSessionCompleteDelegates.RemoveAll(this);
        Sessions->OnDestroySessionCompleteDelegates.RemoveAll(this);
        if (State != EParty::Closing && Sessions->GetNamedSession(NAME_GameSession))
            Sessions->DestroySession(NAME_GameSession);
        Sessions.Reset();
    }
    Super::Deinitialize();
}

bool UDreySteam::Online() const
{
    return Sessions && SteamUser() && SteamUser()->BLoggedOn() && SteamFriends() && SteamMatchmaking() &&
        SteamUtils() && SteamUtils()->GetAppID() == 480;
}

void UDreySteam::Host()
{
    UWorld* World = GetWorld();
    const auto* Lobby = World->GetGameState<AOrbitalGameState>();
    if (!Online() || State != EParty::Solo || !Lobby || Lobby->Phase == EOrbitalPhase::Descent) return;
    if (World->GetNetMode() == NM_Standalone)
    {
        FURL URL = World->URL;
        URL.AddOption(TEXT("listen"));
        if (!World->Listen(URL))
        {
            Message = TEXT("Could not start the Steam listener. Retry or restart Steam.");
            return;
        }
    }
    if (World->GetNetMode() != NM_ListenServer || !SteamDriver(World))
    {
        Message = TEXT("Steam transport unavailable. Restart Drey with Steam running.");
        if (World->GetNetMode() == NM_ListenServer) UGameplayStatics::OpenLevel(this, OrbitalMap);
        return;
    }

    FOnlineSessionSettings Settings;
    Settings.NumPublicConnections = AOrbitalGameState::Capacity;
    Settings.bShouldAdvertise = true;
    Settings.bUsesPresence = true;
    Settings.bUseLobbiesIfAvailable = true;
    Settings.bAllowInvites = true;
    Settings.bAllowJoinViaPresenceFriendsOnly = true;
    Settings.bAllowJoinInProgress = true;
    Settings.Set(DreyKey, DreyBuild, EOnlineDataAdvertisementType::ViaOnlineService);
    State = EParty::Creating;
    Message = TEXT("Creating a friends-only lobby...");
    Deadline = FPlatformTime::Seconds() + 30;
    if (!Sessions->CreateSession(0, NAME_GameSession, Settings) && State == EParty::Creating)
        Created(NAME_GameSession, false);
}

void UDreySteam::Created(FName Name, bool bOK)
{
    if (Name != NAME_GameSession || State != EParty::Creating) return;
    const CSteamID Lobby = LobbyId(Sessions->GetNamedSession(Name));
    if (!bOK || !Online() || !Lobby.IsLobby() || SteamMatchmaking()->GetLobbyOwner(Lobby) != SteamUser()->GetSteamID())
    {
        EndParty(TEXT("Could not create the Steam lobby. Please retry."), true);
        return;
    }
    Deadline = 0;
    State = EParty::Host;
    Message = TEXT("Friends can join while the crew is in Orbital.");
    UE_LOG(LogTemp, Display, TEXT("Drey Steam hosted friends-only lobby, capacity=4 driver=SteamSockets overlay=%d"),
        SteamUtils()->IsOverlayEnabled());
}

void UDreySteam::Invite()
{
    if (State != EParty::Host || !Online()) return;
    const auto UI = IOnlineSubsystem::Get()->GetExternalUIInterface();
    Message = SteamUtils()->IsOverlayEnabled() && UI && UI->ShowInviteUI(0, NAME_GameSession)
        ? TEXT("Invite window opened. Friends should have Drey running.")
        : TEXT("Steam overlay unavailable. Enable it in Steam and restart Drey.");
}

void UDreySteam::Accepted(bool bOK, int32 User, FUniqueNetIdPtr Id, const FOnlineSessionSearchResult& Result)
{
    const auto* Map = GetWorld() ? GetWorld()->GetGameState<AOrbitalGameState>() : nullptr;
    if (!Map || Map->Phase == EOrbitalPhase::Descent) return;
    if (State != EParty::Solo || GetWorld()->GetNetMode() != NM_Standalone)
    {
        Message = TEXT("Leave this crew before accepting another invitation.");
        return;
    }
    const auto& Settings = Result.Session.SessionSettings;
    FString Build;
    if (!bOK || !Online() || !Result.IsValid() || !Settings.Get(DreyKey, Build) || Build != DreyBuild ||
        Settings.BuildUniqueId != GetBuildUniqueId() || !Settings.bUsesPresence || !Settings.bUseLobbiesIfAvailable ||
        !Settings.bAllowJoinViaPresenceFriendsOnly || !Result.Session.OwningUserId.IsValid())
    {
        Message = TEXT("Invite unavailable. Check that both players have the same Drey build.");
        return;
    }
    if (!Settings.bAllowJoinInProgress || !Result.Session.NumOpenPublicConnections)
    {
        Message = TEXT("This crew is full or has already launched.");
        return;
    }
    ExpectedHost = Result.Session.OwningUserId->ToString();
    if (SteamFriends()->GetFriendRelationship(CSteamID(FCString::Strtoui64(*ExpectedHost, nullptr, 10))) != k_EFriendRelationshipFriend)
    {
        Message = TEXT("You must be Steam friends with the host.");
        return;
    }
    State = EParty::Joining;
    Deadline = FPlatformTime::Seconds() + 45;
    Message = TEXT("Joining your friend's crew...");
    if (!Sessions->JoinSession(0, NAME_GameSession, Result) && State == EParty::Joining)
        EndParty(TEXT("Could not join. Ask for a fresh invitation."), false);
}

void UDreySteam::Joined(FName Name, EOnJoinSessionCompleteResult::Type Result)
{
    if (Name != NAME_GameSession || State != EParty::Joining) return;
    FString URL;
    APlayerController* PC = GetGameInstance()->GetFirstLocalPlayerController();
    const CSteamID Lobby = LobbyId(Sessions->GetNamedSession(Name));
    const FString Prefix = TEXT("steam.") + ExpectedHost + TEXT(":");
    if (Result != EOnJoinSessionCompleteResult::Success || !PC || !Online() || !Lobby.IsLobby() ||
        SteamMatchmaking()->GetLobbyOwner(Lobby).ConvertToUint64() != FCString::Strtoui64(*ExpectedHost, nullptr, 10) ||
        !Sessions->GetResolvedConnectString(Name, URL) || !URL.StartsWith(Prefix) || !URL.Mid(Prefix.Len()).IsNumeric())
    {
        EndParty(TEXT("Crew unavailable. Ask the host for a fresh invitation."), false);
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("Drey Steam joined lobby, connecting to host over SteamSockets"));
    PC->ClientTravel(URL, TRAVEL_Absolute);
}

void UDreySteam::Loaded(UWorld* World)
{
    if (!World || World->GetGameInstance() != GetGameInstance()) return;
    if (State == EParty::Joining || State == EParty::Guest)
    {
        if (World->GetNetMode() == NM_Client && SteamDriver(World))
        {
            Deadline = 0;
            State = EParty::Guest;
            Message = TEXT("Connected to your friend's Steam lobby.");
        }
        else EndParty(TEXT("Steam connection lost. Ask for another invitation."), World->GetNetMode() != NM_Standalone);
    }
    else if (State == EParty::Host)
    {
        if (!SteamDriver(World)) EndParty(TEXT("Steam listener stopped. Please host again."), true);
    }
}

void UDreySteam::SetBoarding(bool bOpen)
{
    if (State != EParty::Host) return;
    if (auto* Session = Sessions->GetNamedSession(NAME_GameSession))
    {
        FOnlineSessionSettings Settings = Session->SessionSettings;
        Settings.bAllowJoinInProgress = bOpen;
        Settings.bAllowInvites = bOpen;
        Sessions->UpdateSession(NAME_GameSession, Settings);
    }
}

FString UDreySteam::CheckPeer(const FString& Address, const FUniqueNetIdRepl& Id, bool bMission) const
{
    if (!Sessions && !SteamDriver(GetWorld())) return {};
    // The P2P transport supplies the authenticated remote Steam ID independently
    // of the ID in the Unreal login message. Both must name a friend in our lobby.
    if (!Online() || State != EParty::Host || !SteamDriver(GetWorld()) || !Id.IsValid() || Id.ToString() != Address)
        return TEXT("Join through the host's Steam invitation.");
    // Existing players cross seamlessly and never repeat PreLogin in Blackpine.
    if (bMission) return TEXT("The crew has already launched.");
    const CSteamID Peer(FCString::Strtoui64(*Address, nullptr, 10));
    const CSteamID Lobby = LobbyId(Sessions->GetNamedSession(NAME_GameSession));
    if (Lobby.IsLobby() && SteamMatchmaking()->GetLobbyOwner(Lobby) == SteamUser()->GetSteamID() &&
        SteamFriends()->GetFriendRelationship(Peer) == k_EFriendRelationshipFriend)
    {
        const int32 Count = SteamMatchmaking()->GetNumLobbyMembers(Lobby);
        for (int32 I = 0; I < Count; ++I)
            if (SteamMatchmaking()->GetLobbyMemberByIndex(Lobby, I) == Peer) return {};
    }
    return TEXT("Only Steam friends in this crew can join.");
}

void UDreySteam::Leave()
{
    if (State == EParty::Guest || State == EParty::Host)
        EndParty(TEXT("You left the Steam lobby."), true);
}

void UDreySteam::EndParty(const FString& Reason, bool bReturn)
{
    if (State == EParty::Closing || State == EParty::Solo) return;
    Message = Reason;
    ExpectedHost.Reset();
    State = EParty::Closing;
    Deadline = FPlatformTime::Seconds() + 15;
    if (!Sessions->GetNamedSession(NAME_GameSession) || !Sessions->DestroySession(NAME_GameSession))
        Destroyed(NAME_GameSession, false);
    if (bReturn && GetWorld()) UGameplayStatics::OpenLevel(this, OrbitalMap);
}

void UDreySteam::Destroyed(FName Name, bool bOK)
{
    if (Name != NAME_GameSession || State != EParty::Closing) return;
    State = EParty::Solo;
    Deadline = 0;
}

void UDreySteam::NetworkError(UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Type, const FString& Reason)
{
    if (World && World != GetWorld()) return;
    if (State == EParty::Joining || State == EParty::Guest)
        EndParty(TEXT("Lost the Steam connection. Ask the host for another invite."), false);
}

void UDreySteam::TravelError(UWorld* World, ETravelFailure::Type Type, const FString& Reason)
{
    if (World && World != GetWorld()) return;
    EndParty(TEXT("Travel failed. Check both players have the same build."), false);
}

bool UDreySteam::CheckTimeout(float Delta)
{
    if (Deadline && FPlatformTime::Seconds() > Deadline)
    {
        if (State == EParty::Closing) Destroyed(NAME_GameSession, false);
        else EndParty(TEXT("Steam timed out. Try again from Friends."), true);
    }
    return true;
}
