#include "NibblerVisualComponent.h"

#include "BroodAnimInstance.h"
#include "BroodBody.h"
#include "Animation/AnimSequence.h"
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

    void Seek(USkeletalMeshComponent* Skin, UAnimSequence* Clip, float Time, bool bLoop, bool bIdle = false)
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

        if (UBroodAnimInstance* Player = Cast<UBroodAnimInstance>(Skin->GetAnimInstance()))
        {
            Player->Seek(Clip, Time, bLoop, bIdle);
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
    BaseFur = ConstructorHelpers::FObjectFinder<USkeletalMesh>(TEXT("/Game/Brood/Fur/SK_Fur_Base")).Object;
    MutantFur = ConstructorHelpers::FObjectFinder<USkeletalMesh>(TEXT("/Game/Brood/Fur/SK_Fur_Mutant")).Object;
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
    Skin->SetAnimInstanceClass(UBroodAnimInstance::StaticClass());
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
    const ADreyNibbler& Body = *CastChecked<ADreyNibbler>(GetOwner());
    const float Scale = DreySize::SmallScale(Phase, Time);
    // Both reveal masks use mesh-local centimetres. Keep their ground pivots and scale identical.
    const FTransform GroundPose = Motion.GroundPose(Body, Scale, !Body.IsBroodAirborne());
    Base->SetRelativeTransform(GroundPose);

    UAnimSequence* Ordinary = nullptr;
    UAnimSequence* Changed = nullptr;
    float Position = Time;
    float Radius = 0.f;
    const bool bMoving = Body.GetVelocity().SizeSquared2D() > 25.f;
    bool bIdle = false;
    switch (Phase)
    {
    case PhaseType::Forage:
    case PhaseType::Flee:
        if (Phase == PhaseType::Flee && bMoving && Flee)
        {
            Ordinary = Flee;
            Position = Motion.Advance(Body, 150.f) * Flee->GetPlayLength();
        }
        else
        {
            Ordinary = Forage;
            // Stagger wildlife so the four squirrels don't eat in unison.
            Position += (Body.GetUniqueID() % 127) * .019f;
        }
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
        bIdle = !bMoving;
        if (bIdle && Attack)
        {
            Changed = Attack;
            Position = Attack->GetPlayLength();
        }
        else if (Chase)
        {
            Changed = Chase;
            Position = Motion.Advance(Body, 150.f * Scale) * Chase->GetPlayLength();
        }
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
        NibblerVisual::Seek(Mutant, Changed, Position, Phase == PhaseType::Chase && !bIdle, bIdle);
    }
    // Retract before the wave and regrow only on the fully revealed rig.
    if (Mutant && Radius >= 76.f)
    {
        const float Growth = Phase == PhaseType::Turn ? FMath::SmoothStep(2.54f, 2.84f, Time - DreyTurn::Stare) : 1.f;
        Motion.UpdateFur(*Mutant, MutantFur, 2.3f * Scale, Growth);
    }
    else
    {
        const float Growth = Phase == PhaseType::Turn ? 1.f - FMath::SmoothStep(1.1f, DreyTurn::Stare, Time) : 1.f;
        Motion.UpdateFur(*Base, BaseFur, 2.1f * Scale, Growth);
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

void UNibblerVisualComponent::ApplyWound(const FDreyWound& Wound)
{
    Motion.ApplyWound(Mutant, Wound);
}

void UNibblerVisualComponent::LeaveBody(const FDreyWound& FinalWound, FVector KickDirection)
{
    ApplyWound(FinalWound);
    // The two rigs have different topology. Leave one intact skin even mid-reveal.
    const bool bMutated = Mutant && Mutant->IsVisible() && (!Base->IsVisible() || LastRadius >= 30.f);
    ABroodBody::Drop(bMutated ? Mutant.Get() : Base.Get(), bMutated ? 76.f : 0.f, KickDirection);
}
