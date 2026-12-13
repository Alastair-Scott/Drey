#include "DreyGameMode.h"
#include "DreyPlayerState.h"
#include "DreySteam.h"
#include "Engine/GameInstance.h"
#include "DreyCharacter.h"
#include "DreyGameState.h"
#include "DreyHUD.h"
#include "Blackpine/BlackpineEncounters.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

ADreyGameMode::ADreyGameMode()
{
    // GameModeBase picks an unoccupied PlayerStart using the character capsule.
    PlayerStateClass = ADreyPlayerState::StaticClass();
    GameStateClass = ADreyGameState::StaticClass();
    DefaultPawnClass = ADreyCharacter::StaticClass();
    HUDClass = ADreyHUD::StaticClass();
}

void ADreyGameMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& UniqueId,
    FString& ErrorMessage)
{
    Super::PreLogin(Options, Address, UniqueId, ErrorMessage);
    if (ErrorMessage.IsEmpty())
        ErrorMessage = GetGameInstance()->GetSubsystem<UDreySteam>()->CheckPeer(Address, UniqueId, true);
}

void ADreyGameMode::BeginPlay()
{
    Super::BeginPlay();
    GetWorld()->SpawnActor<ABlackpineEncounters>();
}

#if WITH_EDITOR
// Move one connected player to a test approach without skipping the real encounter triggers.
static FAutoConsoleCommandWithWorldAndArgs PlaceCrew(
    TEXT("Drey.PlaceCrew"), TEXT("Host only. Player index, X Y Z (capsule centre in cm), pitch yaw."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
    {
        if (Args.Num() != 6 || !World || !World->GetAuthGameMode<ADreyGameMode>())
        {
            return;
        }
        int32 Index = FCString::Atoi(*Args[0]);
        for (auto It = World->GetPlayerControllerIterator(); It; ++It)
        {
            APlayerController* PC = It->Get();
            if (Index-- == 0 && PC && PC->GetPawn())
            {
                const FVector Centre(FCString::Atod(*Args[1]), FCString::Atod(*Args[2]), FCString::Atod(*Args[3]));
                const FRotator View(FCString::Atod(*Args[4]), FCString::Atod(*Args[5]), 0);
                if (PC->GetPawn()->TeleportTo(Centre, FRotator(0, View.Yaw, 0)))
                {
                    PC->SetControlRotation(View);
                    PC->ClientSetRotation(View, true);
                    UE_LOG(LogTemp, Display, TEXT("Drey placed %s at %s"), *PC->GetPawn()->GetName(), *Centre.ToString());
                }
                break;
            }
        }
    }), ECVF_Cheat);
#endif
