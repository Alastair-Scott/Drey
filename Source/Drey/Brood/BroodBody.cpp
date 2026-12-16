#include "BroodBody.h"

#include "BroodAnimInstance.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicsEngine/BodyInstance.h"
#include "TimerManager.h"

namespace BroodBodies
{
    constexpr int32 MaxFalling = 6;
    constexpr int32 MaxBodies = 48;

    bool FindFloor(UWorld& World, const FVector& From, FHitResult& Hit)
    {
        return World.LineTraceSingleByObjectType(Hit, From, From - FVector(0, 0, 5000),
            FCollisionObjectQueryParams(ECC_WorldStatic)) && !Hit.bStartPenetrating && Hit.ImpactNormal.Z > .25;
    }
}

ABroodBody::ABroodBody()
{
    PrimaryActorTick.bCanEverTick = false;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("DropOrigin")));
}

void ABroodBody::Drop(USkeletalMeshComponent* Skin, float RevealCm, FVector KickDirection)
{
    if (!Skin || !Skin->GetSkeletalMeshAsset() || !Skin->IsRegistered())
    {
        return;
    }
    UWorld* World = Skin->GetWorld();
    if (!World || World->GetNetMode() == NM_DedicatedServer || World->bIsTearingDown)
    {
        return;
    }

    // Per world, including split PIE sessions. Do this only on a death, never per frame.
    int32 Total = 0, Active = 0;
    ABroodBody* Oldest = nullptr;
    ABroodBody* FirstFalling = nullptr;
    for (TActorIterator<ABroodBody> It(World); It; ++It)
    {
        ++Total;
        if (!Oldest || It->GetGameTimeSinceCreation() > Oldest->GetGameTimeSinceCreation())
        {
            Oldest = *It;
        }
        if (It->Falling)
        {
            ++Active;
            if (!FirstFalling || It->GetGameTimeSinceCreation() > FirstFalling->GetGameTimeSinceCreation())
            {
                FirstFalling = *It;
            }
        }
    }
    if (Total >= BroodBodies::MaxBodies && Oldest)
    {
        if (Oldest->Falling)
        {
            --Active;
        }
        Oldest->Destroy();
    }
    if (Active >= BroodBodies::MaxFalling && FirstFalling)
    {
        FirstFalling->Settle();
    }

    AActor* Victim = Skin->GetOwner();
    FActorSpawnParameters Params;
    Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    if (auto* Body = World->SpawnActor<ABroodBody>(Victim->GetActorLocation(), Victim->GetActorRotation(), Params))
    {
        Body->StartFall(*Skin, RevealCm, KickDirection);
    }
}

void ABroodBody::StartFall(USkeletalMeshComponent& Skin, float RevealCm, FVector KickDirection)
{
    const ACharacter* Victim = CastChecked<ACharacter>(Skin.GetOwner());
    HalfHeight = Victim->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
    RollSign = FMath::RandBool() ? 1.f : -1.f;

    Falling = NewObject<USkeletalMeshComponent>(this, TEXT("Ragdoll"));
    Falling->SetupAttachment(GetRootComponent());
    Falling->SetWorldTransform(Skin.GetComponentTransform());
    Falling->SetSkeletalMeshAsset(Skin.GetSkeletalMeshAsset());
    Falling->SetCustomPrimitiveDataFloatArray(0, Skin.GetCustomPrimitiveData().Data);
    Falling->SetCanEverAffectNavigation(false);
    Falling->SetGenerateOverlapEvents(false);
    Falling->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Falling->SetCollisionObjectType(ECC_PhysicsBody);
    Falling->SetCollisionResponseToAllChannels(ECR_Ignore);
    Falling->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
    Falling->SetAnimInstanceClass(UBroodAnimInstance::StaticClass());
    Falling->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    Falling->RegisterComponent();

    // Copy the blended pose, including any tail lag, before Chaos creates its bodies.
    if (UBroodAnimInstance* Player = Cast<UBroodAnimInstance>(Falling->GetAnimInstance()))
    {
        Player->Freeze(Skin);
        Falling->TickAnimation(0.f, false);
        Falling->RefreshBoneTransforms();
    }
    if (RevealCm >= 0.f)
    {
        if (UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(Falling->GetMaterial(0), this))
        {
            Material->SetScalarParameterValue(TEXT("RevealCM"), RevealCm);
            Falling->SetMaterial(0, Material);
        }
    }

    if (Falling->GetPhysicsAsset())
    {
        Falling->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
        Falling->SetSimulatePhysics(true);
    }
    if (!Falling->IsSimulatingPhysics())
    {
        Settle();
        return;
    }

    if (!KickDirection.IsZero())
    {
        // Replace the incoming lunge. Give each limb its share of the tumble around the centre of mass.
        const FVector Forward = KickDirection.GetSafeNormal2D();
        const FVector Launch = Forward * 900. + FVector::UpVector * 550.;
        const FVector Spin = FVector::CrossProduct(FVector::UpVector, Forward) * 8.5 + Forward * (RollSign * 3.7);
        const FVector Centre = Falling->GetSkeletalCenterOfMass();
        Falling->ForEachBodyBelow(NAME_None, true, false, [&](FBodyInstance* Body)
        {
            Body->SetLinearVelocity(Launch + FVector::CrossProduct(Spin, Body->GetCOMPosition() - Centre), false);
            Body->SetAngularVelocityInRadians(Spin, false);
        });
    }
    else
    {
        // Keep some momentum from the lunge but let the body drop near the hit.
        const FVector Velocity = Victim->GetVelocity();
        const FVector Carry = FVector(Velocity.X, Velocity.Y, 0).GetClampedToMaxSize(480.) * .48;
        Falling->SetAllPhysicsLinearVelocity(Carry + FVector(0, 0, FMath::Clamp(Velocity.Z, -900., 95.)));
        Falling->SetAllPhysicsAngularVelocityInRadians(GetActorForwardVector() * (RollSign * 3.7f));
    }
    Falling->WakeAllRigidBodies();
    // A kicked Nibbler spends over a second airborne. Leave time for the bounce and slide.
    const float SettleDelay = HalfHeight > 200.f || !KickDirection.IsZero() ? 3.f : 1.85f;
    GetWorldTimerManager().SetTimer(SettleTimer, this, &ABroodBody::Settle, SettleDelay, false);
}

void ABroodBody::Settle()
{
    GetWorldTimerManager().ClearTimer(SettleTimer);
    static const FName Pelvis(TEXT("pelvis"));
    const FVector Hip = Falling->GetSocketLocation(Pelvis);
    FTransform Pose = Falling->GetComponentTransform();
    const FVector LocalHip = Pose.InverseTransformPosition(Hip);

    // Chaos handles normal slopes. Reproject early evictions, missed collision and midair falls.
    FHitResult Floor;
    const FVector Start = Hip + FVector(0, 0, HalfHeight * .6);
    bool bRecovered = false;
    if (!BroodBodies::FindFloor(*GetWorld(), Start, Floor))
    {
        bRecovered = true;
        if (!BroodBodies::FindFloor(*GetWorld(), GetActorLocation(), Floor))
        {
            Destroy();
            return;
        }
    }
    const FVector Normal = Floor.ImpactNormal;
    const double Height = FVector::DotProduct(Hip - Floor.ImpactPoint, Normal);
    // An immediate budget eviction still has a standing pose. A real settled hip can sit
    // nearly a full capsule half-height above the floor, particularly on the small rigs.
    const bool bNeedsRoll = !Falling->IsSimulatingPhysics() || GetGameTimeSinceCreation() < .25f;
    if (bNeedsRoll || bRecovered || Height > HalfHeight * 1.35 || Height < 0.)
    {
        if (bNeedsRoll)
        {
            const FQuat Slope = FQuat::FindBetweenNormals(FVector::UpVector, Normal);
            const FQuat Side(GetActorForwardVector(), RollSign * UE_HALF_PI);
            Pose.SetRotation(Slope * Side * GetActorQuat() * FRotator(0, -90, 0).Quaternion());
        }
        // Keep the landing XY even on steep slopes. Move only a missing floor contact.
        const double Clearance = HalfHeight * .42 / Normal.Z;
        const FVector Target = Floor.ImpactPoint + FVector(0, 0, Clearance);
        Pose.AddToTranslation(Target - Pose.TransformPosition(LocalHip));
    }

    // Copy the final blended local bones once, then release the solver, constraints and animation.
    auto* Rest = NewObject<UPoseableMeshComponent>(this, TEXT("Resting"));
    Rest->SetupAttachment(GetRootComponent());
    Rest->SetWorldTransform(Pose);
    Rest->SetCanEverAffectNavigation(false);
    Rest->SetGenerateOverlapEvents(false);
    Rest->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Rest->SetCastShadow(false);
    Rest->SetSkinnedAssetAndUpdate(Falling->GetSkeletalMeshAsset());
    Rest->SetMaterial(0, Falling->GetMaterial(0));
    Rest->SetCustomPrimitiveDataFloatArray(0, Falling->GetCustomPrimitiveData().Data);
    if (Falling->GetNumLODs() > 1)
    {
        Rest->OverrideMinLOD(1);
    }
    Rest->RegisterComponent();
    Rest->CopyPoseFromSkeletalComponent(Falling);
    Rest->RefreshBoneTransforms();
    Rest->SetComponentTickEnabled(false);
    UE_LOG(LogTemp, Verbose, TEXT("Brood settled %s after %.2fs physics=%d hipHeight=%.1f travel=%.1fcm"),
        *GetNameSafe(Falling->GetSkeletalMeshAsset()), GetGameTimeSinceCreation(), Falling->IsSimulatingPhysics(),
        Height, FVector::Dist2D(GetActorLocation(), Hip));
    Falling->DestroyComponent();
    Falling = nullptr;
}
