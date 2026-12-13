#include "HeavyVisualComponent.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"

UHeavyVisualComponent::UHeavyVisualComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
    auto Load = [this](EDreyHeavyKind Kind, const FString& Form, const TCHAR* Action, float StrideCm)
    {
        const FString Path = TEXT("/Game/Brood/") + Form + TEXT("/SK_") + Form + TEXT("/SkeletalMeshes/SK_") + Form;
        FDreyHeavyArt& Entry = Art.Add(Kind);
        Entry.StrideCm = StrideCm;
        Entry.Mesh = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*Path).Object;
        Entry.Pursuit = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + TEXT("Pursuit"))).Object;
        Entry.Action = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + Action)).Object;
    };
    // One complete cycle covers twice the step amplitude divided by stance fraction (pursuit.py).
    Load(EDreyHeavyKind::Springheel, TEXT("Springheel"), TEXT("Vault"), 90.625f);
    Load(EDreyHeavyKind::Bulwark, TEXT("Bulwark"), TEXT("PlateWarning"), 75.f);
    Load(EDreyHeavyKind::Gallnut, TEXT("Gallnut"), TEXT("PouchHeave"), 39.51f);
    Load(EDreyHeavyKind::Matriarch, TEXT("Matriarch"), TEXT("DockRoar"), 137.04f);
}

void UHeavyVisualComponent::UpdatePose(EDreyHeavyKind Kind, bool bActing, float Elapsed)
{
    const FDreyHeavyArt* Entry = Art.Find(Kind);
    ACharacter* Body = Cast<ACharacter>(GetOwner());
    if (!Body || !Entry || !Entry->Mesh || Body->GetNetMode() == NM_DedicatedServer)
    {
        return;
    }

    // Wait for the first replicated kind before allocating a single visual per actor.
    if (!Skin)
    {
        Skin = NewObject<USkeletalMeshComponent>(Body, TEXT("HeavySkin"));
        Skin->SetupAttachment(Body->GetCapsuleComponent());
        Skin->SetRelativeRotation(FRotator(0, -90, 0));
        Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Skin->SetGenerateOverlapEvents(false);
        Skin->SetCanEverAffectNavigation(false);
        Skin->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        Skin->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
        Skin->RegisterComponent();
        Skin->AddTickPrerequisiteActor(Body);
    }
    if (Skin->GetSkeletalMeshAsset() != Entry->Mesh.Get())
    {
        Skin->SetSkeletalMeshAsset(Entry->Mesh);
    }
    const float Scale = DreySize::HeavyScale(Kind);
    Skin->SetRelativeScale3D(FVector(Scale));
    const float HalfHeight = Body->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
    float BakedLiftCm = 0.f;
    if (bActing && Kind == EDreyHeavyKind::Springheel)
    {
        // The capsule flies now. Cancel only the Vault pelvis arc authored in studies.py.
        constexpr float FlightSeconds = 0.76f;
        const float Air = FMath::Clamp((Elapsed - 0.45f) / FlightSeconds, 0.f, 1.f);
        BakedLiftCm = 490.5f * FMath::Square(FlightSeconds) * Air * (1.f - Air);
    }
    Skin->SetRelativeLocation(FVector(0, 0, -HalfHeight - Scale * BakedLiftCm));

    // When blocked or waiting, hold the neutral first frame of the action.
    const bool bRunning = !bActing && Body->GetVelocity().SizeSquared2D() > 25.f;
    UAnimSequence* Clip = bRunning ? Entry->Pursuit.Get() : Entry->Action.Get();
    UAnimSingleNodeInstance* Player = Skin->GetSingleNodeInstance();
    if (!Player || !Clip || Clip->GetPlayLength() <= 0.f)
    {
        return;
    }
    if (Player->GetCurrentAsset() != Clip)
    {
        Player->SetAnimationAsset(Clip, bRunning, 0.f);
        Player->SetPlaying(false);
    }
    // Seek from server phase time, including when a client first sees an action mid-clip.
    const float Time = FMath::Max(0.f, Elapsed);
    const float Length = Clip->GetPlayLength();
    float Position = bActing ? FMath::Min(Time, Length) : 0.f;
    const float StrideCm = Entry->StrideCm * Scale;
    if (bRunning && StrideCm > 0.f)
    {
        const float Travel = Time * Body->GetCharacterMovement()->MaxWalkSpeed;
        Position = FMath::Fmod(Travel, StrideCm) * Length / StrideCm;
    }
    Player->SetPosition(Position, false);
}

FVector UHeavyVisualComponent::GetHeadLocation() const
{
    static const FName Head(TEXT("head"));
    return Skin && Skin->DoesSocketExist(Head) ? Skin->GetSocketLocation(Head) : GetOwner()->GetActorLocation();
}
