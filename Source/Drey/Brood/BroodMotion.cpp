#include "BroodMotion.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

namespace
{
    TAutoConsoleVariable<int32> CVarBroodFur(TEXT("Drey.Fur"), 1,
        TEXT("Show nearby creatures' skinned guard hairs. 0 keeps the original sculpted coat."), ECVF_Scalability);
}

FTransform FBroodMotion::GroundPose(const ACharacter& Body, float Scale, bool bConform, float LiftCm)
{
    const UCharacterMovementComponent* Movement = Body.GetCharacterMovement();
    FVector Target = FVector::UpVector;
    if (bConform && Movement->IsMovingOnGround() && Movement->CurrentFloor.IsWalkableFloor())
    {
        // Reuse the capsule sweep rather than tracing every paw in every swarm.
        const FVector Normal = Movement->CurrentFloor.HitResult.ImpactNormal;
        const FVector Gradient(Normal.X, Normal.Y, 0);
        Target += (Gradient / FMath::Max(.1, Normal.Z)).GetClampedToMaxSize(.32);
    }
    FloorNormal = FMath::VInterpTo(FloorNormal, Target, Body.GetWorld()->GetDeltaSeconds(), 12.f);
    const FVector Up = Body.GetActorQuat().UnrotateVector(FloorNormal.GetSafeNormal());
    const FQuat Slope = FQuat::FindBetweenNormals(FVector::UpVector, Up);
    const float HalfHeight = Body.GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
    return FTransform(Slope * FRotator(0, -90, 0).Quaternion(), FVector(0, 0, -HalfHeight - LiftCm), FVector(Scale));
}

float FBroodMotion::Advance(const ACharacter& Body, float StrideCm)
{
    // Integrate velocity, never replicated position jumps. Cap the rush cadence for
    // the Bulwark's short pursuit steps when the charge force drives it at 12 m/s.
    const float Rate = FMath::Min(5.f, float(Body.GetVelocity().Size2D()) / StrideCm);
    Cycle = FMath::Fmod(Cycle + Rate * Body.GetWorld()->GetDeltaSeconds(), 1.f);
    return Cycle;
}

void FDreyWound::Record(const ACharacter& Body, FVector Impact, FVector Direction, float HealthFraction)
{
    Remaining = FMath::Clamp(HealthFraction, 0.f, 1.f);
    Offset = Body.GetActorTransform().InverseTransformPosition(Impact);
    Ray = Body.GetActorQuat().UnrotateVector(Direction);
}

void FBroodMotion::ApplyWound(USkeletalMeshComponent* Skin, const FDreyWound& Wound)
{
    if (!Skin || Wound.Remaining == LastHealth) return;
    const ACharacter& Body = *CastChecked<ACharacter>(Skin->GetOwner());
    const FVector Hit = Body.GetActorTransform().TransformPosition(Wound.Offset);
    const FVector Direction = Body.GetActorQuat().RotateVector(Wound.Ray);

    // Map the shot line into the bind pose once. The material then carries it with the skin.
    const FName Bone = Skin->FindClosestBone(Hit);
    const int32 Index = Skin->GetBoneIndex(Bone);
    if (Index == INDEX_NONE) return;
    const FTransform Pose = Skin->GetSocketTransform(Bone);
    const FTransform Bind(Skin->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Index));
    const FVector Origin = Bind.TransformPosition(Pose.InverseTransformPosition(Hit));
    const FVector Ray = Bind.TransformVectorNoScale(Pose.InverseTransformVectorNoScale(Direction));
    const float Radius = Body.GetCapsuleComponent()->GetScaledCapsuleRadius() / Skin->GetComponentScale().X;
    const int32 Slot = 4 + 8 * NextMark;
    Skin->SetCustomPrimitiveDataVector3(Slot, Origin);
    Skin->SetCustomPrimitiveDataVector3(Slot + 4, Ray);
    Skin->SetCustomPrimitiveDataVector2(28, FVector2D(1.f - Wound.Remaining, FMath::Max(5.f, Radius * .21f)));
    if (auto* Layer = Fur.Get())
    {
        Layer->SetCustomPrimitiveDataFloatArray(4, MakeArrayView(Skin->GetCustomPrimitiveData().Data).RightChop(4));
    }
    LastHealth = Wound.Remaining;
    NextMark = (NextMark + 1) % 3;
}

void FBroodMotion::UpdateFur(USkeletalMeshComponent& Skin, USkeletalMesh* Hair, float LengthCm, float Amount)
{
    UWorld* World = Skin.GetWorld();
    const APlayerController* Player = World->GetFirstPlayerController();
    USkeletalMeshComponent* Layer = Fur.Get();
    float Visibility = 0.f;
    if (Amount > 0.f && Hair && CVarBroodFur.GetValueOnGameThread() && Player && Player->PlayerCameraManager)
    {
        const FVector Camera = Player->PlayerCameraManager->GetCameraLocation();
        const float Distance = float(FVector::Distance(Camera, Skin.GetComponentLocation()));
        // Account for the third-person camera arm behind the player.
        const float Range = FMath::Clamp(LengthCm * 155.f, 650.f, 1800.f);
        Visibility = Amount * (1.f - FMath::SmoothStep(.65f * Range, Range, Distance));
    }
    if (Visibility <= 0.f)
    {
        if (Layer && Layer->IsVisible())
        {
            Layer->SetVisibility(false);
            Lag = LagRate = FVector::ZeroVector;
        }
        return;
    }

    AActor* Body = Skin.GetOwner();
    if (Layer && (Layer->GetAttachParent() != &Skin || Layer->GetSkeletalMeshAsset() != Hair))
    {
        // Only the first mutation changes skeleton. Never share transforms across the two rigs.
        Layer->DestroyComponent();
        Layer = nullptr;
    }
    if (!Layer)
    {
        Layer = NewObject<USkeletalMeshComponent>(Body);
        Layer->SetupAttachment(&Skin);
        Layer->SetCanEverAffectNavigation(false);
        Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Layer->SetGenerateOverlapEvents(false);
        Layer->SetCastShadow(false);
        Layer->bUseBoundsFromLeaderPoseComponent = true;
        Layer->SetReceivesDecals(false);
        Layer->SetSkeletalMeshAsset(Hair);
        Layer->SetLeaderPoseComponent(&Skin);
        Layer->SetCustomPrimitiveDataFloatArray(0, Skin.GetCustomPrimitiveData().Data);
        Layer->RegisterComponent();
        Fur = Layer;
    }
    if (!Layer->IsVisible())
    {
        Layer->SetVisibility(true);
    }
    const float T = Body->GetGameTimeSinceCreation();
    const FVector Breeze(.034 * FMath::Sin(4.2f*T), .048 * FMath::Sin(3.3f*T), .016 * FMath::Sin(5.1f*T));
    const FVector Drag = Breeze - Body->GetVelocity().GetClampedToMaxSize(850.) * .00033;
    FMath::SpringDamper(Lag, LagRate, Drag, FVector::ZeroVector, World->GetDeltaSeconds(), 4.8f, .67f);
    const FVector Bend = Lag.GetClampedToMaxSize(.38) * (LengthCm * Visibility);
    // Vertex alpha is zero at the root and proportional to each tip's length.
    Layer->SetCustomPrimitiveDataVector4(0, FVector4(Bend, -1.14 * LengthCm * (1.f - Visibility)));
}
