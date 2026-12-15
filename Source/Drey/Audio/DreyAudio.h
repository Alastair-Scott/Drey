#pragma once

#include "CoreMinimal.h"

class ACharacter;
class ADreyNibbler;
class ADreyHeavy;
enum class EDreyLoadout : uint8;
enum class EDreyHeavyKind : uint8;
enum class EDreyNibblerPhase : uint8;

// Local playback only. Elapsed times are in seconds on the replicated phase clock.
namespace DreyAudio
{
    // Linear 0..1 gains for this world. Safe before the audio subsystem begins play.
    void SetLevels(UWorld* World, float Master, float Ambience, float Music, float SFX);
    // Local weather cover for both the rain emitter and the mix. Pass the pawn position in cm.
    float StationShelter(FVector Position);
    void UpdateNibbler(ADreyNibbler* Subject, EDreyNibblerPhase Phase, float Elapsed);
    void UpdateHeavy(ADreyHeavy* Subject, EDreyHeavyKind Kind, bool bActing, float Elapsed);
    void PlayDeath(UWorld* World, FVector Origin, bool bHeadshot, bool bGallnut);
    void PlayDeathCall(ACharacter* Creature);
    void PlayPain(UWorld* World, FVector Origin, bool bHeavy);
    void PlayAcid(UWorld* World, FVector Origin);
    // Once per pulse. Only the shooter's machine supplies hit and critical feedback.
    void PlayShot(UWorld* World, FVector Origin, EDreyLoadout Loadout, bool bHit, bool bCritical);
    // Call at start and on success only, once per shell for Scout.
    void PlayReload(UWorld* World, FVector Origin, EDreyLoadout Kit, bool bComplete);
    // Only the player whose health dropped hears their helmet microphone.
    void PlayHurt(UWorld* World);
    void PlayHeal(UWorld* World, FVector Origin);
    void PlayRoll(UWorld* World, FVector Origin);
    void PlayMillWarning(UWorld* World, FVector Origin, float Elapsed = 0.f);
}
