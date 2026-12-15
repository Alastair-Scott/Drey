#include "BroodAnimInstance.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstanceProxy.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"
#include "ReferenceSkeleton.h"

namespace
{
    struct FBroodBone
    {
        FCompactPoseBoneIndex Index{INDEX_NONE};
        FQuat Bind = FQuat::Identity;

        // Each rig has different bone roll. Express the offsets in the imported mesh axes.
        void Cache(const FBoneContainer& Bones, FName Name)
        {
            const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
            int32 MeshIndex = Ref.FindBoneIndex(Name);
            Index = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
            Bind = FQuat::Identity;
            while (MeshIndex != INDEX_NONE)
            {
                Bind = Ref.GetRefBonePose()[MeshIndex].GetRotation() * Bind;
                MeshIndex = Ref.GetParentIndex(MeshIndex);
            }
        }

        void Rotate(FCompactPose& Pose, float Pitch, float Yaw) const
        {
            if (Index.GetInt() != INDEX_NONE)
            {
                const FQuat Delta = FQuat(FVector::UpVector, FMath::DegreesToRadians(Yaw))
                                  * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Pitch));
                FTransform& Local = Pose[Index];
                Local.SetRotation((Local.GetRotation() * Bind.Inverse() * Delta * Bind).GetNormalized());
            }
        }
    };

    struct FBroodProxy final : FAnimSingleNodeInstanceProxy
    {
        explicit FBroodProxy(UAnimInstance* Instance) : FAnimSingleNodeInstanceProxy(Instance) {}

        TArray<FTransform> Snapshot;
        float BlendDuration = 0.f;
        float BlendAge = 0.f;
        bool bFrozen = false;
        bool bIdle = false;
        float VaultAir = 0.f;

        virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override
        {
            FAnimSingleNodeInstanceProxy::PreUpdate(Instance, DeltaSeconds);
            const AActor* Owner = Instance->GetSkelMeshComponent()->GetOwner();
            if (!Owner || bFrozen)
            {
                return;
            }

            BlendAge += DeltaSeconds;
            if (BlendAge >= BlendDuration)
            {
                Snapshot.Reset();
            }
            const float Yaw = float(Owner->GetActorRotation().Yaw);
            const float YawSpeed = bHasHeading && DeltaSeconds > SMALL_NUMBER
                ? FMath::FindDeltaAngleDegrees(Heading, Yaw) / DeltaSeconds : 0.f;
            Heading = Yaw;
            bHasHeading = true;
            // Let the tail follow a turn, then overshoot slightly as the animal straightens.
            const float Target = FMath::Clamp(-YawSpeed * .044f, -17.f, 17.f);
            FMath::SpringDamper(Lag, LagRate, Target, 0.f, DeltaSeconds, 3.4f, .72f);
            const float Phase = (Owner->GetUniqueID() % 127) * .049f;
            Clock = Owner->GetGameTimeSinceCreation() + Phase;
        }

        virtual bool Evaluate(FPoseContext& Output) override
        {
            FCompactPose& Pose = Output.Pose;
            const FBoneContainer& Bones = Pose.GetBoneContainer();
            if (!bFrozen)
            {
                FAnimSingleNodeInstanceProxy::Evaluate(Output);
                if (bIdle || VaultAir > 0.f || FMath::Abs(Lag) > .1f)
                {
                    AddSecondaryMotion(Pose);
                }
            }
            else
            {
                Output.ResetToRefPose();
            }
            if (!Snapshot.IsEmpty())
            {
                const float Alpha = bFrozen ? 0.f : FMath::SmoothStep(0.f, BlendDuration, BlendAge);
                for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
                {
                    const int32 Source = Bones.MakeMeshPoseIndex(Bone).GetInt();
                    if (Snapshot.IsValidIndex(Source))
                    {
                        Pose[Bone].BlendWith(Snapshot[Source], 1.f - Alpha);
                    }
                }
            }
            return true;
        }

    private:
        bool bHasHeading = false;
        float Heading = 0.f;
        float Lag = 0.f;
        float LagRate = 0.f;
        float Clock = 0.f;
        TOptional<uint16> CachedSerial;
        FBroodBone Neck, Head, EarL, EarR, Tail[6];
        FBroodBone Pelvis, ArmL, ArmR, ThighL, ThighR;

        void AddSecondaryMotion(FCompactPose& Pose)
        {
            const FBoneContainer& Bones = Pose.GetBoneContainer();
            if (!CachedSerial.IsSet() || CachedSerial.GetValue() != Bones.GetSerialNumber())
            {
                CachedSerial = Bones.GetSerialNumber();
                Neck.Cache(Bones, TEXT("neck"));
                Head.Cache(Bones, TEXT("head"));
                EarL.Cache(Bones, TEXT("ear_L"));
                EarR.Cache(Bones, TEXT("ear_R"));
                Pelvis.Cache(Bones, TEXT("pelvis"));
                ArmL.Cache(Bones, TEXT("upper_arm_L"));
                ArmR.Cache(Bones, TEXT("upper_arm_R"));
                ThighL.Cache(Bones, TEXT("thigh_L"));
                ThighR.Cache(Bones, TEXT("thigh_R"));
                for (int32 I = 0; I < UE_ARRAY_COUNT(Tail); ++I)
                {
                    Tail[I].Cache(Bones, FName(*FString::Printf(TEXT("tail_%02d"), I + 1)));
                }
            }
            if (bIdle)
            {
                const float Breath = FMath::Sin(Clock * 3.4f);
                const float Look = 5.f * FMath::Sin(Clock * 1.8f) + 2.f * FMath::Sin(Clock * 3.9f);
                Neck.Rotate(Pose, 1.7f * Breath, .4f * Look);
                Head.Rotate(Pose, -.9f * Breath, .6f * Look);
                EarL.Rotate(Pose, 12.f * FMath::SmoothStep(.9f, 1.f, FMath::Sin(Clock * 4.3f)), 0.f);
                EarR.Rotate(Pose, 9.f * FMath::SmoothStep(.9f, 1.f, FMath::Sin(Clock * 3.1f)), 0.f);
            }
            if (VaultAir > 0.f)
            {
                // Pitch through the apex while the head stays on target. Reach the front
                // paws ahead of the dive, then draw the hind legs under for contact.
                const float Stretch = FMath::Sin(PI * VaultAir);
                const float Pitch = 15.f * FMath::Sin(2.f * PI * VaultAir);
                const float Reach = Stretch * (10.f + 17.f * VaultAir);
                Pelvis.Rotate(Pose, Pitch, 0.f);
                Neck.Rotate(Pose, -.65f * Pitch, 0.f);
                ArmL.Rotate(Pose, Reach, 4.f * Stretch);
                ArmR.Rotate(Pose, Reach, -4.f * Stretch);
                ThighL.Rotate(Pose, -.8f * Pitch, 0.f);
                ThighR.Rotate(Pose, -.8f * Pitch, 0.f);
                for (int32 I = 0; I < UE_ARRAY_COUNT(Tail); ++I)
                {
                    const float Sweep = FMath::Sin(2.f * PI * VaultAir - .45f * I);
                    Tail[I].Rotate(Pose, 3.5f * Sweep * Stretch, 0.f);
                }
            }
            for (int32 I = 0; I < UE_ARRAY_COUNT(Tail); ++I)
            {
                const float Wave = bIdle ? FMath::Sin(Clock * 2.1f - .38f * I) : 0.f;
                Tail[I].Rotate(Pose, .7f * Wave, Lag * (I == 0 ? .4f : .12f) + 1.5f * Wave);
            }
        }
    };
}

FAnimInstanceProxy* UBroodAnimInstance::CreateAnimInstanceProxy()
{
    return new FBroodProxy(this);
}

void UBroodAnimInstance::Seek(UAnimSequence* Clip, float Seconds, bool bLoop, bool bIdle, float VaultAir)
{
    if (!Clip || Clip->GetPlayLength() <= 0.f)
    {
        return;
    }
    FBroodProxy& Proxy = GetProxyOnGameThread<FBroodProxy>();
    Proxy.VaultAir = VaultAir < 1.f ? VaultAir : 0.f;
    if (GetCurrentAsset() != Clip || Proxy.bIdle != bIdle)
    {
        if (GetCurrentAsset())
        {
            Proxy.Snapshot = GetSkelMeshComponent()->GetBoneSpaceTransforms();
            Proxy.BlendAge = 0.f;
            Proxy.BlendDuration = bLoop || bIdle ? .115f : .075f;
        }
        Proxy.bIdle = bIdle;
        SetAnimationAsset(Clip, bLoop, 0.f);
        SetPlaying(false);
    }
    const float Length = Clip->GetPlayLength();
    SetPosition(bLoop ? FMath::Fmod(Seconds, Length) : FMath::Min(Seconds, Length), false);
}

void UBroodAnimInstance::Freeze(USkeletalMeshComponent& Source)
{
    FBroodProxy& Proxy = GetProxyOnGameThread<FBroodProxy>();
    Proxy.Snapshot = Source.GetBoneSpaceTransforms();
    Proxy.bFrozen = true;
}
