#include "HeavyVisualComponent.h"

#include "BroodAnimInstance.h"
#include "BroodBody.h"
#include "Animation/AnimSequence.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    // Heavy bodies ignore the spring arm. Hide only a local foreground intersection
    // so a charge from behind cannot put the camera inside the creature.
    bool CoversCamera(const ADreyHeavy& Body)
    {
        const APlayerController* Player = Body.GetWorld()->GetFirstPlayerController();
        if (!Player || !Player->PlayerCameraManager || !Player->GetViewTarget()) return false;
        const FVector Eye = Player->PlayerCameraManager->GetCameraLocation();
        const FVector ToPawn = Player->GetViewTarget()->GetActorLocation() - Eye;
        const FVector Offset = Body.GetActorLocation() - Eye;
        if (FVector::DotProduct(Offset, ToPawn) >= ToPawn.SizeSquared()) return false;
        const UCapsuleComponent* Capsule = Body.GetCapsuleComponent();
        return FMath::Abs(Offset.Z) <= Capsule->GetScaledCapsuleHalfHeight() + 20 &&
            Offset.SizeSquared2D() < FMath::Square(Capsule->GetScaledCapsuleRadius() + 36.f);
    }
}

UHeavyVisualComponent::UHeavyVisualComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
    auto Load = [this](EDreyHeavyKind Kind, const FString& Form, const TCHAR* Action, float StrideCm, float FurCm, const TCHAR* Walk = TEXT("Pursuit"))
    {
        const FString Path = TEXT("/Game/Brood/") + Form + TEXT("/SK_") + Form + TEXT("/SkeletalMeshes/SK_") + Form;
        FDreyHeavyArt& Entry = Art.Add(Kind);
        Entry.StrideCm = StrideCm;
        Entry.FurLengthCm = FurCm;
        Entry.Fur = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*(TEXT("/Game/Brood/Fur/SK_Fur_") + Form)).Object;
        Entry.Mesh = ConstructorHelpers::FObjectFinder<USkeletalMesh>(*Path).Object;
        Entry.Pursuit = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + Walk)).Object;
        Entry.Action = ConstructorHelpers::FObjectFinder<UAnimSequence>(*(Path + Action)).Object;
        return Path;
    };
    // One complete cycle covers twice the step amplitude divided by stance fraction (pursuit.py).
    Load(EDreyHeavyKind::Springheel, TEXT("Springheel"), TEXT("Vault"), 90.625f, 3.4f);
    Load(EDreyHeavyKind::Bulwark, TEXT("Bulwark"), TEXT("PlateWarning"), 75.f, 4.4f);
    Load(EDreyHeavyKind::Gallnut, TEXT("Gallnut"), TEXT("PouchHeave"), 39.51f, 2.9f);

    // The Queen advances 2.12 m per unscaled cycle (Queen/author.py).
    const FString Queen = Load(EDreyHeavyKind::Matriarch, TEXT("Matriarch"), TEXT("Swipe"), 212.f, 9.7f, TEXT("Biped"));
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
        Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Skin->SetGenerateOverlapEvents(false);
        Skin->SetCanEverAffectNavigation(false);
        Skin->SetSkeletalMeshAsset(Entry->Mesh);
        Skin->SetAnimInstanceClass(UBroodAnimInstance::StaticClass());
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
    float BakedLiftCm = 0.f;
    float VaultAir = 0.f;
    if (bActing && Kind == EDreyHeavyKind::Springheel)
    {
        // The capsule flies now. Cancel only the Vault pelvis arc authored in studies.py.
        VaultAir = FMath::Clamp((Elapsed - .45f) / DreySpring::Flight, 0.f, 1.f);
        BakedLiftCm = 490.5f * FMath::Square(DreySpring::Flight) * VaultAir * (1.f - VaultAir);
    }
    // Keep the boss upright and preserve the authored world-space launch socket.
    const bool bConform = Kind != EDreyHeavyKind::Matriarch && !(bActing && Kind == EDreyHeavyKind::Springheel);
    Skin->SetRelativeTransform(Motion.GroundPose(*Body, Scale, bConform, Scale * BakedLiftCm));
    const bool bObscured = CoversCamera(*Body);
    Skin->SetHiddenInGame(bObscured);
    Motion.UpdateFur(*Skin, Entry->Fur, Entry->FurLengthCm * Scale, bObscured ? 0.f : 1.f);

    // The alert idle adds breathing and glances over the smaller species' neutral pose.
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
    if (UBroodAnimInstance* Player = Cast<UBroodAnimInstance>(Skin->GetAnimInstance()))
    {
        // Server time controls contact cues. Only ordinary gait follows measured movement.
        float Seconds = bActing || bQueenIdle ? FMath::Max(0.f, Elapsed) : 0.f;
        if (bRunning && Clip)
        {
            Seconds = Motion.Advance(*Body, Entry->StrideCm * Scale) * Clip->GetPlayLength();
        }
        Player->Seek(Clip, Seconds, bRunning || bQueenIdle, !bRunning && !bActing && !bQueenIdle, VaultAir);
    }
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

void UHeavyVisualComponent::ApplyWound(const FDreyWound& Wound)
{
    Motion.ApplyWound(Skin, Wound);
}

void UHeavyVisualComponent::LeaveBody(const FDreyWound& FinalWound)
{
    ApplyWound(FinalWound);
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
