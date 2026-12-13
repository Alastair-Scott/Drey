#include "DreyPlayerState.h"
#include "Net/UnrealNetwork.h"

void ADreyPlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(ADreyPlayerState, Kills);
    DOREPLIFETIME(ADreyPlayerState, SpecialKills);
    DOREPLIFETIME(ADreyPlayerState, MatriarchDamage);
}
