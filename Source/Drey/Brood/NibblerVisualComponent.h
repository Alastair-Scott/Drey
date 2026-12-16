#pragma once

#include "CoreMinimal.h"
#include "BroodMotion.h"
#include "Components/ActorComponent.h"
#include "../DreyNibbler.h"
#include "NibblerVisualComponent.generated.h"

class UAnimSequence;
class UMaterialInstanceDynamic;
class USkeletalMesh;
class USkeletalMeshComponent;

UCLASS()
class DREY_API UNibblerVisualComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UNibblerVisualComponent();
    void UpdatePose(EDreyNibblerPhase Phase, float Elapsed);
    void ApplyWound(const FDreyWound& Wound);
    void LeaveBody(const FDreyWound& FinalWound, FVector KickDirection);
    FVector GetHeadLocation() const;

protected:
    virtual void BeginPlay() override;

private:
    FBroodMotion Motion;

    USkeletalMeshComponent* CreateSkin(USkeletalMesh* Mesh, FName Name);

    UPROPERTY()
    TObjectPtr<USkeletalMesh> BaseMesh;
    UPROPERTY()
    TObjectPtr<USkeletalMesh> MutantMesh;
    UPROPERTY()
    TObjectPtr<USkeletalMesh> BaseFur;
    UPROPERTY()
    TObjectPtr<USkeletalMesh> MutantFur;
    UPROPERTY()
    TObjectPtr<UAnimSequence> Forage;
    UPROPERTY()
    TObjectPtr<UAnimSequence> Flee;
    UPROPERTY()
    TObjectPtr<UAnimSequence> StopWatch;
    UPROPERTY()
    TObjectPtr<UAnimSequence> TurnBase;
    UPROPERTY()
    TObjectPtr<UAnimSequence> TurnMutant;
    UPROPERTY()
    TObjectPtr<UAnimSequence> Chase;
    UPROPERTY()
    TObjectPtr<UAnimSequence> Attack;

    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Base;
    UPROPERTY(Transient)
    TObjectPtr<USkeletalMeshComponent> Mutant;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> BaseMaterial;
    UPROPERTY(Transient)
    TObjectPtr<UMaterialInstanceDynamic> MutantMaterial;

    float LastRadius = -1.f;
};
