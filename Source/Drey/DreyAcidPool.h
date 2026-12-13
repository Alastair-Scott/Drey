#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DreyAcidPool.generated.h"

class ADreyGameState;
class UDecalComponent;
class UInstancedStaticMeshComponent;

// A landed pool survives its source. Actor replication supplies the pose and lifetime.
UCLASS()
class DREY_API ADreyAcidPool final : public AActor
{
    GENERATED_BODY()

public:
    ADreyAcidPool();
#if WITH_EDITOR
    static void CacheEffectShaders();
#endif
    static void Land(ADreyGameState& Game, const FHitResult& Floor, int32 SplashDamage);
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;

private:
    UPROPERTY()
    TObjectPtr<UDecalComponent> Spatter;

    UPROPERTY()
    TObjectPtr<UInstancedStaticMeshComponent> Film;

    UPROPERTY()
    TObjectPtr<UInstancedStaticMeshComponent> Depths;

    UPROPERTY()
    TObjectPtr<UInstancedStaticMeshComponent> Bubbles;

    double NextPulse = 0;
    void DamageInside(int32 Damage);
};
