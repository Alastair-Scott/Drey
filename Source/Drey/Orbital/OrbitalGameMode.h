#pragma once

#include "CoreMinimal.h"
#include "../DreyLoadout.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "OrbitalGameMode.generated.h"

namespace Orbital { class SLobby; }

UENUM()
enum class EOrbitalPhase : uint8 { Chart, Bay, Descent };

USTRUCT()
struct FOrbitalSeat
{
    GENERATED_BODY()

    UPROPERTY()
    FString Name;

    UPROPERTY()
    bool bHost = false;

    UPROPERTY()
    EDreyLoadout Loadout = EDreyLoadout::Lead;

    UPROPERTY()
    bool bReady = false;

    bool IsOccupied() const { return !Name.IsEmpty(); }
};

UCLASS()
class AOrbitalGameState : public AGameStateBase
{
    GENERATED_BODY()

public:
    AOrbitalGameState();
    static constexpr int32 Capacity = 4;
    // One replicated deadline keeps boarding and atmospheric flight in sync for late packets.
    static constexpr float BoardingSeconds = 3.75f;
    static constexpr float DropSeconds = 4.f;

    UPROPERTY(Replicated)
    TArray<FOrbitalSeat> Seats;

    UPROPERTY(Replicated)
    EOrbitalPhase Phase = EOrbitalPhase::Chart;

    UPROPERTY(Replicated)
    double LandAt = 0;

    UPROPERTY(Replicated)
    FString LaunchError;

    int32 CrewCount() const;
    bool CanLaunch() const;
    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

UCLASS()
class AOrbitalController : public APlayerController
{
    GENERATED_BODY()

public:
    AOrbitalController();

    UPROPERTY(Replicated)
    int32 SeatIndex = INDEX_NONE;

    UFUNCTION(Exec)
    void OrbitalSelect();

    UFUNCTION(Exec)
    void OrbitalReady();

    UFUNCTION(Exec)
    void OrbitalLaunch();

    UFUNCTION(Exec)
    void OrbitalStatus();

    UFUNCTION(Exec)
    void OrbitalFriends();

    UFUNCTION(Exec)
    void OrbitalHost();

    UFUNCTION(Exec)
    void OrbitalLeave();

    UFUNCTION(Exec)
    void OrbitalLoadout(int32 Number);

    UFUNCTION(Server, Reliable)
    void ServerChooseLoadout(int32 Index);

    // A hard engine content reference keeps the projection plane in packaged builds.
    UPROPERTY()
    TObjectPtr<class UStaticMesh> ProjectionPlane;

    virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
    virtual void ReceivedPlayer() override;
    virtual void PlayerTick(float DeltaTime) override;
    virtual bool InputKey(const FInputKeyEventArgs& Params) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
    UFUNCTION(Server, Reliable)
    void ServerSelectBlackpine();

    UFUNCTION(Server, Reliable)
    void ServerToggleReady();

    UFUNCTION(Server, Reliable)
    void ServerLaunch();

    UPROPERTY(Transient)
    TArray<TObjectPtr<class UTexture2D>> Art;

    TSharedPtr<Orbital::SLobby> Lobby;
};

UCLASS()
class AOrbitalGameMode : public AGameModeBase
{
    GENERATED_BODY()

public:
    AOrbitalGameMode();
    virtual void PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId,
        FString& ErrorMessage) override;
    virtual FString InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId,
        const FString& Options, const FString& Portal) override;
    virtual void GenericPlayerInitialization(AController* NewPlayer) override;
    virtual void Logout(AController* Exiting) override;
    virtual void HandleStartingNewPlayer_Implementation(APlayerController* NewPlayer) override {}

    void Launch(AOrbitalController* Requester);

private:
    FString AdmissionError() const;
    void TravelToBlackpine();
};
