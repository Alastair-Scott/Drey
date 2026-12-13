#include "NibblerVisualComponent.h"

#include "BroodBody.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace NibblerVisual
{
    // Match the authored wave across the chest, face and tail. The head emerges on the rattle.
    float RevealRadius(float Seconds)
    {
        constexpr float Time[] = {0.f, .21f, .66f, 1.f, 1.48f, 2.02f, 2.54f};
        constexpr float Radius[] = {0.f, 9.2f, 14.5f, 32.3f, 35.8f, 57.4f, 76.f};
        for (int32 Index = 1; Index < UE_ARRAY_COUNT(Time); ++Index)
        {
            if (Seconds <= Time[Index])
            {
                const float Alpha = FMath::SmoothStep(Time[Index-1], Time[Index], Seconds);
                return FMath::Lerp(Radius[Index-1], Radius[Index], Alpha);
            }
        }
        return 76.f;
    }

    void Seek(USkeletalMeshComponent* Skin, UAnimSequence* Clip, float Time, bool bLoop)
    {
        if (Skin->IsVisible() != (Clip != nullptr))
        {
            Skin->SetVisibility(Clip != nullptr);
            Skin->SetComponentTickEnabled(Clip != nullptr);
        }
        if (!Clip)
        {
            return;
        }

        if (UAnimSingleNodeInstance* Player = Skin->GetSingleNodeInstance())
        {
            if (Player->GetCurrentAsset() != Clip)
            {
                // Authoritative phase time drives playback, including late relevance and rewinds.
                Player->SetAnimationAsset(Clip, bLoop, 0.f);
                Player->SetPlaying(false);
            }
            const float Length = Clip->GetPlayLength();
            Player->SetPosition(bLoop ? FMath::Fmod(Time, Length) : FMath::Min(Time, Length), false);
        }
    }
}

UNibblerVisualComponent::UNibblerVisualComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
    // Hard references keep both rigs and their animation sequences in the packaged game.
    const FString BasePath = TEXT("/Game/Brood/Base/SK_Base/SkeletalMeshes/SK_Base");
    const FString MutantPath = TEXT("/Game/Brood/Mutant/SK_Mutant/SkeletalMeshes/SK_Mutant");
    BaseMesh = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*BasePath).Object;
    MutantMesh = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*MutantPath).Object;
    auto Sequence = [](const FString& Path)
    {
        return ConstructorHelpers::FObjectFinder<UAnimSequence>(*Path).Object.Get();
    };
    Forage = Sequence(BasePath + TEXT("Forage"));
    Flee = Sequence(BasePath + TEXT("Flee"));
    StopWatch = Sequence(BasePath + TEXT("StopWatch"));
    TurnBase = Sequence(BasePath + TEXT("TurnBase"));
    TurnMutant = Sequence(MutantPath + TEXT("TurnMutant"));
    Chase = Sequence(MutantPath + TEXT("Chase"));
    Attack = Sequence(MutantPath + TEXT("Attack"));
}

USkeletalMeshComponent* UNibblerVisualComponent::CreateSkin(USkeletalMesh* Mesh, FName Name)
{
    auto* Skin = NewObject<USkeletalMeshComponent>(GetOwner(), Name);
    Skin->SetupAttachment(GetOwner()->GetRootComponent());
    Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Skin->SetGenerateOverlapEvents(false);
    Skin->SetCanEverAffectNavigation(false);
    Skin->SetSkeletalMeshAsset(Mesh);
    Skin->SetAnimationMode(EAnimationMode::AnimationSingleNode);
    Skin->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Skin->SetVisibility(false);
    Skin->RegisterComponent();
    Skin->SetComponentTickEnabled(false);
    Skin->AddTickPrerequisiteActor(GetOwner());
    return Skin;
}

void UNibblerVisualComponent::BeginPlay()
{
    Super::BeginPlay();
    const bool bSquirrel = GetOwner()->IsA<ADreySquirrel>();
    if (GetOwner()->GetNetMode() == NM_DedicatedServer || !BaseMesh || (!bSquirrel && !MutantMesh))
    {
        return;
    }
    Base = CreateSkin(BaseMesh, TEXT("NibblerBaseSkin"));
    if (bSquirrel)
    {
        // Forage and Flee use the base material's default RevealCM of zero.
        return;
    }
    Mutant = CreateSkin(MutantMesh, TEXT("NibblerMutantSkin"));
    BaseMaterial = Base->CreateDynamicMaterialInstance(0);
    MutantMaterial = Mutant->CreateDynamicMaterialInstance(0);
}

void UNibblerVisualComponent::UpdatePose(EDreyNibblerPhase Phase, float Elapsed)
{
    if (!Base)
    {
        return;
    }

    using PhaseType = EDreyNibblerPhase;
    const float Time = FMath::Max(Elapsed, 0.f);
    const float HalfHeight = CastChecked<ACharacter>(GetOwner())->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
    const float Scale = DreySize::SmallScale(Phase, Time);
    // Both reveal masks use mesh-local centimetres. Keep their ground pivots and scale identical.
    const FTransform GroundPose(FRotator(0, -90, 0), FVector(0, 0, -HalfHeight), FVector(Scale));
    Base->SetRelativeTransform(GroundPose);

    UAnimSequence* Ordinary = nullptr;
    UAnimSequence* Changed = nullptr;
    float Position = Time;
    float Radius = 0.f;
    switch (Phase)
    {
    case PhaseType::Forage:
        Ordinary = Forage;
        break;
    case PhaseType::Flee:
        Ordinary = Flee;
        break;
    case PhaseType::Turn:
        if (Time < DreyTurn::Stare)
        {
            Ordinary = StopWatch;
            Position = Time * .75f / DreyTurn::Stare;
        }
        else
        {
            const float Seconds = Time - DreyTurn::Stare;
            Position = Seconds * 1.45f / (DreyTurn::Launch - DreyTurn::Stare);
            Radius = NibblerVisual::RevealRadius(Seconds);
            if (Radius < 76.f)
            {
                Ordinary = TurnBase;
            }
            Changed = TurnMutant;
        }
        break;
    case PhaseType::Chase:
        Changed = Chase;
        Radius = 76.f;
        break;
    case PhaseType::Attack:
        Changed = Attack;
        Radius = 76.f;
        break;
    }

    if (Radius != LastRadius && BaseMaterial && MutantMaterial)
    {
        static const FName Parameter(TEXT("RevealCM"));
        BaseMaterial->SetScalarParameterValue(Parameter, Radius);
        MutantMaterial->SetScalarParameterValue(Parameter, Radius);
        LastRadius = Radius;
    }
    NibblerVisual::Seek(Base, Ordinary, Position, Phase == PhaseType::Forage || Phase == PhaseType::Flee);
    if (Mutant)
    {
        Mutant->SetRelativeTransform(GroundPose);
        NibblerVisual::Seek(Mutant, Changed, Position, Phase == PhaseType::Chase);
    }
}

FVector UNibblerVisualComponent::GetHeadLocation() const
{
    static const FName Head(TEXT("head"));
    const USkeletalMeshComponent* Skin = LastRadius >= 30.f ? Mutant.Get() : Base.Get();
    if (Skin && Skin->IsVisible() && Skin->DoesSocketExist(Head))
    {
        return Skin->GetSocketLocation(Head);
    }
    return GetOwner()->GetActorTransform().TransformPosition(FVector(28, 0, 7));
}

void UNibblerVisualComponent::LeaveBody()
{
    // The two rigs have different topology. Leave one intact skin even mid-reveal.
    const bool bMutated = Mutant && Mutant->IsVisible() && (!Base->IsVisible() || LastRadius >= 30.f);
    ABroodBody::Drop(bMutated ? Mutant.Get() : Base.Get(), bMutated ? 76.f : 0.f);
}
