#include "NibblerReviewActor.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "GroomComponent.h"
#include "GroomAsset.h"
#include "GroomCache.h"
#include "Materials/MaterialInstanceDynamic.h"

ANibblerReviewActor::ANibblerReviewActor()
{
    PrimaryActorTick.bCanEverTick=true;
    Creature=CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Creature"));
    SetRootComponent(Creature);
    Creature->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Creature->VisibilityBasedAnimTickOption=EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    for(const TCHAR* Name : {TEXT("BodyFur"),TEXT("TailFur"),TEXT("LeftEarFur"),TEXT("RightEarFur")})
    {
        auto* Groom=CreateDefaultSubobject<UGroomComponent>(Name);
        Groom->SetupAttachment(Creature);Groom->SimulationSettings.bOverrideSettings=true;Groom->SetEnableSimulation(false);
        Fur.Add(Groom);
    }
}

void ANibblerReviewActor::OnConstruction(const FTransform& Transform)
{
    Super::OnConstruction(Transform);ApplyPreview();
}
void ANibblerReviewActor::BeginPlay()
{
    Super::BeginPlay();ApplyPreview();
    if(LoopMutationPreview)ApplyForm(ENibblerForm::Unmutated);
}
void ANibblerReviewActor::ApplyForm(ENibblerForm Form)
{
    ActiveForm=Form;
    auto& Assets=Form==ENibblerForm::Unmutated?Unmutated:Form==ENibblerForm::Mutating?Mutating:Mutated;
    for(auto Groom:Fur){Groom->SetGroomCache(nullptr);Groom->SetGroomAsset(nullptr);}
    Creature->SetSkeletalMesh(Assets.Mesh);
    Creature->SetBoundsScale(Form==ENibblerForm::Mutating?3.f:1.f);
    Creature->EmptyOverrideMaterials();MutationMaterial=nullptr;
    if(Assets.Animation)Creature->PlayAnimation(Assets.Animation,Form!=ENibblerForm::Mutating);
    else Creature->SetAnimation(nullptr);
    Creature->SetForceRefPose(ReferencePosePreview&&Form!=ENibblerForm::Mutating);
    for(int32 Index=0;Index<Fur.Num();++Index)
    {
        auto* Groom=Fur[Index].Get();
        Groom->SetRelativeTransform(FTransform::Identity);
        auto* Binding=Assets.Bindings.IsValidIndex(Index)?Assets.Bindings[Index].Get():nullptr;
        if(Assets.Grooms.IsValidIndex(Index))Groom->SetGroomAsset(Assets.Grooms[Index],Binding);
        if(Assets.Caches.IsValidIndex(Index)&&Assets.Caches[Index])
        {
            Groom->SetGroomCache(Assets.Caches[Index]);Groom->SetManualTick(true);
        }
        else Groom->SetManualTick(false);
        Groom->SetEnableSimulation(false);
        Groom->SetBoundsScale(Form==ENibblerForm::Mutating?2.f:1.f);
    }
    if(Form==ENibblerForm::Mutating)MutationMaterial=Creature->CreateDynamicMaterialInstance(0);
}
void ANibblerReviewActor::ApplyPreview()
{
    ApplyForm(PreviewForm);SetReviewTime(PreviewTime);
}
void ANibblerReviewActor::BeginMutation()
{
    Elapsed=0;ApplyForm(ENibblerForm::Mutating);SetReviewTime(0);
}
void ANibblerReviewActor::SetReviewTime(float Seconds)
{
    const float Time=FMath::Clamp(Seconds,0.f,3.f);
    Creature->SetPosition(Time,false);Creature->TickAnimation(0,false);Creature->RefreshBoneTransforms();
    if(ActiveForm==ENibblerForm::Mutating)
    {
        if(MutationMaterial&&Creature->GetAnimInstance())
            MutationMaterial->SetScalarParameterValue(TEXT("Mutation"),Creature->GetAnimInstance()->GetCurveValue(TEXT("Mutation")));
        for(auto Groom:Fur)
        {
            // UE 5.9's manual tick currently ignores its looping argument. Keep
            // the final sample below the wrap boundary until the form switches.
            const float CacheTime=FMath::Min(Time,FMath::Max(0.f,Groom->GetGroomCacheDuration()-.001f));
            Groom->TickAtThisTime(CacheTime,true,false,false);
            // Manual cache playback bypasses the bound-skin path that normally
            // refreshes groom bounds. Growing fur also needs new voxel/shadow bounds.
            Groom->UpdateBounds();
            Groom->MarkRenderTransformDirty();
        }
    }
}
void ANibblerReviewActor::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(FreezePreview){SetReviewTime(PreviewTime);return;}
    if(LoopMutationPreview)
    {
        LoopElapsed+=DeltaSeconds;
        if(LoopElapsed>=8.f){LoopElapsed=0;ApplyForm(ENibblerForm::Unmutated);}
        if(LoopElapsed>=2.f&&LoopElapsed<5.f)
        {
            if(ActiveForm!=ENibblerForm::Mutating)BeginMutation();
            SetReviewTime(LoopElapsed-2.f);
        }
        else if(LoopElapsed>=5.f&&ActiveForm!=ENibblerForm::Mutated)ApplyForm(ENibblerForm::Mutated);
    }
    else if(ActiveForm==ENibblerForm::Mutating)
    {
        Elapsed+=DeltaSeconds;SetReviewTime(Elapsed);
        if(Elapsed>=3.f)ApplyForm(ENibblerForm::Mutated);
    }
}


FString ANibblerReviewActor::DescribeFurWidths() const
{
    FString Report;
    const FNibblerFormAssets* Forms[] = {&Unmutated,&Mutating,&Mutated};
    const TCHAR* Names[] = {TEXT("Base"),TEXT("Transform"),TEXT("Mutant")};
    for(int32 Form=0;Form<3;++Form)
    {
        for(int32 Part=0;Part<Forms[Form]->Grooms.Num();++Part)
        {
            const auto* Asset=Forms[Form]->Grooms[Part].Get();
            if(!Asset)continue;
            FGroomCacheAnimationData CacheFrame;
            auto* Cache=Forms[Form]->Caches.IsValidIndex(Part)?Forms[Form]->Caches[Part].Get():nullptr;
            const bool HasCache=Cache&&Cache->GetGroomDataAtTime(2.999f,false,CacheFrame);
            const auto& Groups=Asset->GetHairGroupsPlatformData();
            for(int32 Group=0;Group<Groups.Num();++Group)
            {
                const float StaticRadius=Groups[Group].Strands.BulkData.Header.MaxRadius;
                const float CacheRadius=HasCache&&CacheFrame.GroupsData.IsValidIndex(Group)?CacheFrame.GroupsData[Group].StrandData.MaxRadius:0.f;
                Report+=FString::Printf(TEXT("%s part %d group %d static_radius_cm %.9g cache_radius_cm %.9g\n"),Names[Form],Part,Group,StaticRadius,CacheRadius);
            }
        }
    }
    return Report;
}
