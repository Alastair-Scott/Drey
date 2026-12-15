#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimSequence.h"
#include "OrbitalGameMode.h"
#include "UObject/StrongObjectPtr.h"

class ACameraActor;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

namespace Orbital
{
    // Screen-space anchors shared by the camera staging and the clickable nameplates.
    inline constexpr float PodCentres[] = {272, 624, 976, 1328};
    static_assert(UE_ARRAY_COUNT(PodCentres) == AOrbitalGameState::Capacity);

    // The camera actor owns every transient component. One local set per game viewport.
    class FStage
    {
    public:
        void Build(AOrbitalController& Player);
        void Update(AOrbitalController& Player, const AOrbitalGameState& State, bool bLoadout);
        void Close();

        bool CanShow(EOrbitalPhase Phase) const;
        static bool IsBoarding(const AOrbitalGameState& State);

    private:
        void UpdateFitting(const FOrbitalSeat& Seat, int32 Slot, double Now, bool bCut);
        void UpdateBay(const AOrbitalGameState& State, int32 Mine, bool bCut);

        TWeakObjectPtr<ACameraActor> Camera;
        TStrongObjectPtr<UAnimSequence> Board;
        TStrongObjectPtr<UAnimSequence> Idle;
        TWeakObjectPtr<USkeletalMeshComponent> FittingPilot;
        TWeakObjectPtr<USkeletalMeshComponent> FittingProp;
        TWeakObjectPtr<UStaticMeshComponent> FittingMedicPouch;
        int32 FittingSlot = INDEX_NONE;
        EDreyLoadout FittingRole = EDreyLoadout::Lead;
        double FittingStart = 0.;
        TWeakObjectPtr<UStaticMeshComponent> Hatches[AOrbitalGameState::Capacity];
        TWeakObjectPtr<UStaticMeshComponent> Moon;
        TWeakObjectPtr<USkeletalMeshComponent> Crew[AOrbitalGameState::Capacity];
        TWeakObjectPtr<UStaticMeshComponent> Signals[AOrbitalGameState::Capacity];
        TWeakObjectPtr<UPointLightComponent> Beacons[AOrbitalGameState::Capacity];
        TWeakObjectPtr<USceneComponent> Capsules[AOrbitalGameState::Capacity];
        int32 LastSignal[AOrbitalGameState::Capacity] = {-1, -1, -1, -1};
        bool bBridgeBuilt = false;
        bool bBayBuilt = false;
        bool bFlightBuilt = false;
        bool bPreview = false;
        bool bBoarding = false;
        EOrbitalPhase LastPhase = EOrbitalPhase::Chart;
    };
}
