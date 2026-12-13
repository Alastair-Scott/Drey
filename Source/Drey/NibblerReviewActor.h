#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NibblerReviewActor.generated.h"
class USkeletalMesh;
class USkeletalMeshComponent;
class UAnimSequence;
class UGroomAsset;
class UGroomBindingAsset;
class UGroomCache;
class UGroomComponent;
class UMaterialInstanceDynamic;

UENUM(BlueprintType)
enum class ENibblerForm : uint8 { Unmutated, Mutating, Mutated };

USTRUCT(BlueprintType)
struct FNibblerFormAssets
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<USkeletalMesh> Mesh;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<UAnimSequence> Animation;
    // Order: body, tail, left ear, right ear.
    UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<TObjectPtr<UGroomAsset>> Grooms;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<TObjectPtr<UGroomBindingAsset>> Bindings;
    UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<TObjectPtr<UGroomCache>> Caches;
};

/** Review and exercise the same assets used by a future gameplay creature. */
UCLASS()
class DREY_API ANibblerReviewActor : public AActor
{
    GENERATED_BODY()
public:
    ANibblerReviewActor();
    virtual void OnConstruction(const FTransform& Transform) override;
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<USkeletalMeshComponent> Creature;
    UPROPERTY(VisibleAnywhere) TArray<TObjectPtr<UGroomComponent>> Fur;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") FNibblerFormAssets Unmutated;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") FNibblerFormAssets Mutating;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") FNibblerFormAssets Mutated;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") ENibblerForm PreviewForm=ENibblerForm::Unmutated;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") bool LoopMutationPreview=false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") bool FreezePreview=false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Nibbler") bool ReferencePosePreview=false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Interp, Category="Nibbler", meta=(ClampMin="0",ClampMax="3")) float PreviewTime=0;
    UFUNCTION(BlueprintCallable, CallInEditor, Category="Nibbler") void ApplyPreview();
    UFUNCTION(BlueprintCallable, Category="Nibbler") void BeginMutation();
    UFUNCTION(BlueprintCallable, Category="Nibbler") void SetReviewTime(float Seconds);
    UFUNCTION(BlueprintCallable, Category="Nibbler") FString DescribeFurWidths() const;
private:
    void ApplyForm(ENibblerForm Form);
    ENibblerForm ActiveForm=ENibblerForm::Unmutated;
    float Elapsed=0;
    float LoopElapsed=0;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> MutationMaterial;
};
