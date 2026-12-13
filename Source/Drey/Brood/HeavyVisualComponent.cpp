#include "HeavyVisualComponent.h"

#include "BroodBody.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UObject/ConstructorHelpers.h"

UHeavyVisualComponent::UHeavyVisualComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
    auto Load = [this](EDreyHeavyKind Kind, const FString& Form, const TCHAR* Action, float StrideCm, const TCHAR* Walk = TEXT("Pursuit"))
    {
        const FString Path = TEXT("/Game/Brood/") + Form + TEXT("/SK_") + Form + TEXT("/SkeletalMeshes/SK_") + Form;
        FDreyHeavyArt& Entry = Art.Add(Kind);
        Entry.StrideCm = StrideCm;
        Entry.Mesh = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*Path).Object;
        Entry.Pursuit = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + Walk)).Object;
        Entry.Action = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + Action)).Object;
        return Path;
    };
    // One complete cycle covers twice the step amplitude divided by stance fraction (pursuit.py).
    Load(EDreyHeavyKind::Springheel, TEXT("Springheel"), TEXT("Vault"), 90.625f);
    Load(EDreyHeavyKind::Bulwark, TEXT("Bulwark"), TEXT("PlateWarning"), 75.f);
    Load(EDreyHeavyKind::Gallnut, TEXT("Gallnut"), TEXT("PouchHeave"), 39.51f);

    // The Queen advances 2.12 m per unscaled cycle (Queen/author.py).
    const FString Queen = Load(EDreyHeavyKind::Matriarch, TEXT("Matriarch"), TEXT("Swipe"), 212.f, TEXT("Biped"));
    QueenIdle = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Queen + TEXT("Sentinel"))).Object;
    QueenBrood = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Queen + TEXT("Brood"))).Object;
    QueenCharge = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Queen + TEXT("Charge"))).Object;
}

void UHeavyVisualComponent::UpdatePose(EDreyHeavyKind Kind, bool bActing, float Elapsed)
{
    const FDreyHeavyArt* Entry = Art.Find(Kind);
    ADreyHeavy* Body = Cast<ADreyHeavy>(GetOwner());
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
    if (Kind == EDreyHeavyKind::Gallnut || !PouchLights.IsEmpty())
    {
        UpdatePouches(Elapsed, Kind == EDreyHeavyKind::Gallnut && bActing);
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

    // The smaller species hold their neutral action frame when stationary.
    const bool bRunning = !bActing && Body->GetVelocity().SizeSquared2D() > 25.f;
    UAnimSequence* Clip = bRunning ? Entry->Pursuit.Get() : Entry->Action.Get();
    const bool bQueenIdle = Kind == EDreyHeavyKind::Matriarch && !bActing && !bRunning;
    if (bQueenIdle)
    {
        Clip = QueenIdle.Get();
    }
    else if (Kind == EDreyHeavyKind::Matriarch && bActing)
    {
        switch (Body->GetQueenAction())
        {
        case EDreyQueenAction::Brood:  Clip = QueenBrood.Get(); break;
        case EDreyQueenAction::Charge: Clip = QueenCharge.Get(); break;
        case EDreyQueenAction::Swipe:  Clip = Entry->Action.Get(); break;
        case EDreyQueenAction::None:   Clip = QueenIdle.Get(); break;
        }
    }
    UAnimSingleNodeInstance* Player = Skin->GetSingleNodeInstance();
    if (!Player || !Clip || Clip->GetPlayLength() <= 0.f)
    {
        return;
    }
    if (Player->GetCurrentAsset() != Clip)
    {
        Player->SetAnimationAsset(Clip, bRunning || bQueenIdle, 0.f);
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
    else if (bQueenIdle)
    {
        Position = FMath::Fmod(Time, Length);
    }
    Player->SetPosition(Position, false);
}

FVector UHeavyVisualComponent::GetHeadLocation() const
{
    static const FName Head(TEXT("head"));
    return Skin && Skin->DoesSocketExist(Head) ? Skin->GetSocketLocation(Head) : GetOwner()->GetActorLocation();
}

FVector UHeavyVisualComponent::GetMouthLocation() const
{
    const ADreyHeavy* Body = CastChecked<ADreyHeavy>(GetOwner());
    const float Scale = DreySize::HeavyScale(Body->Kind);
    const FVector Forward = Body->GetActorForwardVector();
    const FVector Up = Body->GetActorUpVector();
    const FVector Feet = Body->GetActorLocation() - Up * Body->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();

    // Measured at the open jaw during Brood. Keep the spawn centre beyond the projecting incisors.
    const FVector Fallback = Feet + (Forward * 286.f + Up * 237.f) * Scale;
    static const FName Jaw(TEXT("jaw"));
    if (Skin && Skin->DoesSocketExist(Jaw))
    {
        const FVector Mouth = Skin->GetSocketLocation(Jaw) + (Forward * 89.f - Up * 19.f) * Scale;
        // A hitch can skip straight from inhalation to launch before the mesh evaluates its new pose.
        if (FVector::DistSquared(Mouth, Fallback) < FMath::Square(20.f * Scale))
        {
            return Mouth;
        }
    }
    return Fallback;
}

void UHeavyVisualComponent::LeaveBody()
{
    ABroodBody::Drop(Skin);
}

void UHeavyVisualComponent::UpdatePouches(float Elapsed, bool bSpitting)
{
    constexpr float Release = 1.12f;
    const float Charge = bSpitting ? FMath::Clamp(Elapsed / Release, 0.f, 1.f) : 0.f;
    const float Flash = Charge * (1.f - FMath::SmoothStep(Release, Release + .21f, Elapsed));
    if (Flash > 0.f && PouchLights.IsEmpty())
    {
        for (const FName Bone : { FName(TEXT("pouch_1_L")), FName(TEXT("pouch_1_R")) })
        {
            const int32 Index = Skin->GetBoneIndex(Bone);
            if (Index == INDEX_NONE)
            {
                continue;
            }
            // Place each light just outside the glossy sac, expressed in the moving pouch's space.
            const FTransform Bind(Skin->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Index));
            const FVector Edge(FMath::Sign(Bind.GetLocation().X) * 21., 59., 41.);
            auto* Light = NewObject<UPointLightComponent>(GetOwner());
            Light->SetupAttachment(Skin, Bone);
            Light->SetRelativeLocation(Bind.InverseTransformPosition(Edge));
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetCastShadows(false);
            Light->SetIntensityUnits(ELightUnits::Candelas);
            Light->SetAttenuationRadius(63.f);
            Light->SetVolumetricScatteringIntensity(0.f);
            Light->SetIntensity(0.f);
            Light->RegisterComponent();
            PouchLights.Add(Light);
        }
    }
    for (UPointLightComponent* Light : PouchLights)
    {
        if (Flash > 0.f)
        {
            Light->SetLightColor(FLinearColor(.045f + .23f * Charge, 1.f, .008f));
            Light->SetIntensity(Flash * (2.f + 13.f * Flash * Flash));
        }
        if (Light->IsVisible() != (Flash > 0.f))
        {
            Light->SetVisibility(Flash > 0.f);
        }
    }
}
