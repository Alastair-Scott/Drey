#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Interfaces/OnlineSessionInterface.h"
#include "DreySteam.generated.h"

// The named lobby survives both directions of map travel.
UCLASS()
class UDreySteam : public UGameInstanceSubsystem
{
    GENERATED_BODY()

public:
    enum class EParty { Solo, Creating, Host, Joining, Guest, Closing };

    void Initialize(FSubsystemCollectionBase& Collection) override;
    void Deinitialize() override;
    bool Online() const;
    EParty Party() const { return State; }
    const FString& Status() const { return Message; }
    void Host();
    void Invite();
    void Leave();
    void SetBoarding(bool bOpen);
    FString CheckPeer(const FString& Address, const FUniqueNetIdRepl& Id, bool bMission) const;

private:
    EParty State = EParty::Solo;
    IOnlineSessionPtr Sessions;
    FString Message;
    FString ExpectedHost;
    double Deadline = 0;
    FTSTicker::FDelegateHandle Watchdog;

    void Created(FName Name, bool bOK);
    void Accepted(bool bOK, int32 User, FUniqueNetIdPtr Id, const FOnlineSessionSearchResult& Result);
    void Joined(FName Name, EOnJoinSessionCompleteResult::Type Result);
    void Destroyed(FName Name, bool bOK);
    void EndParty(const FString& Reason, bool bReturn);
    void Loaded(UWorld* World);
    void NetworkError(UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Type, const FString& Reason);
    void TravelError(UWorld* World, ETravelFailure::Type Type, const FString& Reason);
    bool CheckTimeout(float Delta);
};
