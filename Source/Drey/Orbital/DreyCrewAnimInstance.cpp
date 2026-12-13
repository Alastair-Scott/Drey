#include "DreyCrewAnimInstance.h"

#include "Animation/AnimSingleNodeInstanceProxy.h"
#include "BoneContainer.h"
#include "BonePose.h"

namespace
{
    FCompactPoseBoneIndex CrewBone(const FCompactPose& Pose, FName Name)
    {
        const FBoneContainer& Bones = Pose.GetBoneContainer();
        return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetPoseBoneIndexForBoneName(Name)));
    }

    FTransform CrewParentFrame(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
    {
        FTransform Frame = FTransform::Identity;
        for (auto Parent = Pose.GetParentBoneIndex(Bone); Pose.IsValidIndex(Parent); Parent = Pose.GetParentBoneIndex(Parent))
        {
            Frame *= Pose[Parent];
        }
        return Frame;
    }

    // Steer two segments in the animated parent frames, preserving length and twist.
    void PoseLimb(FCompactPose& Pose, FName UpperName, FName LowerName, FName TipName,
        const FVector& UpperDirection, const FVector& LowerDirection, float Weight)
    {
        const FCompactPoseBoneIndex Upper = CrewBone(Pose, UpperName);
        const FCompactPoseBoneIndex Lower = CrewBone(Pose, LowerName);
        const FCompactPoseBoneIndex Tip = CrewBone(Pose, TipName);
        if (!Pose.IsValidIndex(Upper) || !Pose.IsValidIndex(Lower) || !Pose.IsValidIndex(Tip) ||
            Pose.GetParentBoneIndex(Lower) != Upper || Pose.GetParentBoneIndex(Tip) != Lower)
        {
            return;
        }

        FQuat ParentRotation = CrewParentFrame(Pose, Upper).GetRotation();
        const auto Steer = [&](FCompactPoseBoneIndex Bone, FCompactPoseBoneIndex Child, const FVector& Direction)
        {
            const FQuat Current = Pose[Bone].GetRotation();
            const FVector Axis = Current.RotateVector(Pose[Child].GetTranslation()).GetSafeNormal();
            const FVector Target = ParentRotation.UnrotateVector(Direction.GetSafeNormal());
            const FQuat Delta = FQuat::FindBetweenNormals(Axis, Target);
            const FQuat Result = FQuat::Slerp(Current, Delta * Current, Weight);
            Pose[Bone].SetRotation(Result);
            ParentRotation = ParentRotation * Result;
        };
        Steer(Upper, Lower, UpperDirection);
        Steer(Lower, Tip, LowerDirection);
    }

    struct FCarryPose
    {
        float Inset, Reach, Drop, CarryYaw, CarryPitch, Flare, Kick;
    };

    // Pose the two arms against the same rigid prop. Clamp a distant target to
    // the animated arm span instead of stretching a forearm or moving the torso.
    FVector ReachGrip(FCompactPose& Pose, bool bRight, FVector Wrist, FQuat Grip, float Flare)
    {
        const FName ArmName = bRight ? TEXT("upperarm_r") : TEXT("upperarm_l");
        const FName ElbowName = bRight ? TEXT("lowerarm_r") : TEXT("lowerarm_l");
        const FName HandName = bRight ? TEXT("hand_r") : TEXT("hand_l");
        const auto Arm = CrewBone(Pose, ArmName);
        const auto Elbow = CrewBone(Pose, ElbowName);
        const auto Hand = CrewBone(Pose, HandName);
        if (!Pose.IsValidIndex(Arm) || !Pose.IsValidIndex(Elbow) || !Pose.IsValidIndex(Hand) ||
            Pose.GetParentBoneIndex(Elbow) != Arm || Pose.GetParentBoneIndex(Hand) != Elbow)
        {
            return Wrist;
        }

        const FVector Shoulder = CrewParentFrame(Pose, Arm).TransformPosition(Pose[Arm].GetTranslation());
        const double A = Pose[Elbow].GetTranslation().Size(), B = Pose[Hand].GetTranslation().Size();
        const FVector Line = Wrist - Shoulder;
        const FVector Axis = Line.GetSafeNormal();
        const double Span = FMath::Clamp(Line.Size(), FMath::Abs(A - B) + .1, A + B - .1);
        const double Along = (A * A - B * B + Span * Span) / (2 * Span);
        const FVector Pole(bRight ? -Flare : Flare, -.35, -1);
        const FVector Out = FVector::VectorPlaneProject(Pole, Axis).GetSafeNormal();
        const FVector Bend = Axis * Along + Out * FMath::Sqrt(FMath::Max(0., A * A - Along * Along));
        PoseLimb(Pose, ArmName, ElbowName, HandName, Bend, Axis * Span - Bend, 1.f);

        // Manny's left and right knuckles point along opposite local X axes.
        const FQuat Palm(bRight ? FVector::UpVector : FVector::ForwardVector, UE_DOUBLE_PI);
        Pose[Hand].SetRotation(CrewParentFrame(Pose, Hand).GetRotation().Inverse() * Grip * Palm);
        return Shoulder + Axis * Span;
    }

    void PoseGear(FCompactPose& Pose, EDreyLoadout Kit, float Blend, float ViewPitch, float PulseKick)
    {
        // Inset, reach, drop (cm), yaw and pitch at rest, elbow flare and kick.
        static constexpr FCarryPose Poses[] = {
            {3, 26, 11, 29, -18, .62f, 4},
            {5, 23, 15, 37, -24, .78f, 9},
            {0, 28, 21, 20, -13, 1.1f, 3},
            {6, 24, 12, 40, -12, .42f, 2}
        };
        const auto Arm = CrewBone(Pose, TEXT("upperarm_r"));
        if (!Pose.IsValidIndex(Arm) || uint32(Kit) >= UE_ARRAY_COUNT(Poses))
        {
            return;
        }
        const FCarryPose& P = Poses[int32(Kit)];
        const float Kick = P.Kick * PulseKick;
        const float Pitch = FMath::Lerp(P.CarryPitch, ViewPitch, Blend) + Kick;
        const FQuat Grip = FRotator(Pitch, 90.f - P.CarryYaw * (1.f - Blend), 0).Quaternion();
        const FVector Shoulder = CrewParentFrame(Pose, Arm).TransformPosition(Pose[Arm].GetTranslation());
        const FQuat Lift(FVector::ForwardVector, FMath::DegreesToRadians(.65f * ViewPitch * Blend));
        // Clear the right shoulder pad when viewed over the crew member's back.
        const float Side = FMath::Lerp(P.Inset, Kit == EDreyLoadout::Heavy ? -16.f : -10.f, Blend);
        const float Drop = FMath::Lerp(P.Drop + 8.f, Kit == EDreyLoadout::Heavy ? 1.f : 3.f, Blend);
        const FVector Wrist = Shoulder + FVector(Side, 0, -Drop)
            + Lift.RotateVector(FVector(0, P.Reach - .65f * Kick, 0));
        // The supporting arm reaches furthest. If it runs out of span, draw
        // the prop back with that hand so neither glove detaches at steep pitch.
        const FVector Support = Grip.RotateVector(Kit == EDreyLoadout::Heavy ?
            FVector(12, -16, 1) : FVector(14, -13, 1));
        const FVector Left = ReachGrip(Pose, false, Wrist + Support, Grip, .45f);
        ReachGrip(Pose, true, Left - Support, Grip, P.Flare);

        // Start from the reference curl so swinging fingers in the gait cannot
        // open the gloves. Skip stripped finger chains at lower LODs.
        static const FName Fingers[][3] = {
            {TEXT("index_01_r"), TEXT("index_02_r"), TEXT("index_03_r")},
            {TEXT("middle_01_r"), TEXT("middle_02_r"), TEXT("middle_03_r")},
            {TEXT("ring_01_r"), TEXT("ring_02_r"), TEXT("ring_03_r")},
            {TEXT("pinky_01_r"), TEXT("pinky_02_r"), TEXT("pinky_03_r")},
            {TEXT("index_01_l"), TEXT("index_02_l"), TEXT("index_03_l")},
            {TEXT("middle_01_l"), TEXT("middle_02_l"), TEXT("middle_03_l")},
            {TEXT("ring_01_l"), TEXT("ring_02_l"), TEXT("ring_03_l")},
            {TEXT("pinky_01_l"), TEXT("pinky_02_l"), TEXT("pinky_03_l")}
        };
        for (const auto& Finger : Fingers)
        {
            for (int32 I = 0; I < 3; ++I)
            {
                const auto Joint = CrewBone(Pose, Finger[I]);
                if (!Pose.IsValidIndex(Joint)) break;
                const FQuat Curl(FVector::UpVector, I == 1 ? -.85 : -.48);
                Pose[Joint].SetRotation(Pose.GetRefPose(Joint).GetRotation() * Curl);
            }
        }
    }

    void PoseRoll(FCompactPose& Pose, const FVector& Direction, float Progress)
    {
        const FCompactPoseBoneIndex Pelvis = CrewBone(Pose, TEXT("pelvis"));
        if (!Pose.IsValidIndex(Pelvis))
        {
            return;
        }

        // Manny faces mesh +Y. Curl the torso, bring up the knees and guard the helmet.
        const float Tuck = FMath::SmoothStep(0.f, .22f, FMath::Min(Progress, 1.f - Progress));
        const auto Curl = [&](FName Name, float Degrees)
        {
            const FCompactPoseBoneIndex Bone = CrewBone(Pose, Name);
            if (Pose.IsValidIndex(Bone))
            {
                const FVector Axis = CrewParentFrame(Pose, Bone).GetRotation().UnrotateVector(FVector::ForwardVector);
                const FQuat Bend(Axis, FMath::DegreesToRadians(-Degrees * Tuck));
                Pose[Bone].SetRotation(Bend * Pose[Bone].GetRotation());
            }
        };
        Curl(TEXT("spine_01"), 24.f);
        Curl(TEXT("spine_03"), 23.f);
        Curl(TEXT("spine_05"), 18.f);
        Curl(TEXT("neck_01"), 22.f);
        PoseLimb(Pose, TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"),
            FVector(-.14, .96, .24), FVector(.05, -.65, -.76), Tuck);
        PoseLimb(Pose, TEXT("thigh_l"), TEXT("calf_l"), TEXT("foot_l"),
            FVector(.14, .96, .24), FVector(-.05, -.65, -.76), Tuck);
        PoseLimb(Pose, TEXT("upperarm_r"), TEXT("lowerarm_r"), TEXT("hand_r"),
            FVector(-.23, .44, -.87), FVector(.44, .75, .49), Tuck);
        PoseLimb(Pose, TEXT("upperarm_l"), TEXT("lowerarm_l"), TEXT("hand_l"),
            FVector(.23, .44, -.87), FVector(-.44, .75, .49), Tuck);

        // Spin the pelvis around the centre of the tucked body. Leave the
        // animation root, movement smoothing and camera attachment untouched.
        const FVector Axis = FVector::CrossProduct(FVector::UpVector, Direction);
        const double Angle = 2.0 * UE_DOUBLE_PI * FMath::SmoothStep(.05f, .95f, Progress);
        const FQuat Turn(Axis, Angle);
        const FQuat Parent = CrewParentFrame(Pose, Pelvis).GetRotation();
        FTransform& Hips = Pose[Pelvis];
        const FVector Pivot(0, 20, 7);
        const double Height = 51.0 - 15.0 * FMath::Square(Direction.X * FMath::Sin(Angle));
        const FVector Target = FVector(0, 0, Height) - Turn.RotateVector(Pivot);
        Hips.SetTranslation(FMath::Lerp(Hips.GetTranslation(), Parent.UnrotateVector(Target), Tuck));
        Hips.SetRotation(Parent.Inverse() * Turn * Parent * Hips.GetRotation());
    }

    struct FCrewAnimProxy final : FAnimSingleNodeInstanceProxy
    {
        explicit FCrewAnimProxy(UAnimInstance* Instance) : FAnimSingleNodeInstanceProxy(Instance) {}

        FVector RollDirection = FVector::ZeroVector;
        float RollProgress = 1.f;
        EDreyLoadout Loadout = EDreyLoadout::Lead;
        float Blend = 0.f;
        float ViewPitch = 0.f;
        float PulseKick = 0.f;

        virtual bool Evaluate(FPoseContext& Output) override
        {
            if (!FAnimSingleNodeInstanceProxy::Evaluate(Output))
            {
                return false;
            }

            PoseGear(Output.Pose, Loadout, Blend, ViewPitch, PulseKick);
            if (RollProgress > 0.f && RollProgress < 1.f)
            {
                PoseRoll(Output.Pose, RollDirection, RollProgress);
            }
            return true;
        }
    };
}

void UDreyCrewAnimInstance::SetRollPose(const FVector& MeshDirection, float Progress)
{
    auto& Proxy = GetProxyOnGameThread<FCrewAnimProxy>();
    Proxy.RollDirection = MeshDirection;
    Proxy.RollProgress = Progress;
}

FAnimInstanceProxy* UDreyCrewAnimInstance::CreateAnimInstanceProxy()
{
    return new FCrewAnimProxy(this);
}

void UDreyCrewAnimInstance::SetPulsePose(EDreyLoadout Kit, float Weight, float Pitch, float Kick)
{
    auto& Proxy = GetProxyOnGameThread<FCrewAnimProxy>();
    Proxy.Loadout = Kit;
    Proxy.Blend = Weight;
    Proxy.ViewPitch = Pitch;
    Proxy.PulseKick = Kick;
}
