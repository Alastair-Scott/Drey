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

    struct FReloadMotion
    {
        FVector Wrist;      // From the animated right shoulder in mesh space.
        FRotator Grip;
        FVector Sweep;      // Free hand excursion from its usual support pose.
        float Turn;
        float Nod;
        float OpenPalm;
    };

    FReloadMotion ReloadMotion(EDreyLoadout Kit, float Progress)
    {
        const auto Beat = [Progress](float Start, float Peak, float End)
        {
            return FMath::SmoothStep(Start, Peak, Progress) * (1.f - FMath::SmoothStep(Peak, End, Progress));
        };

        switch (Kit)
        {
        case EDreyLoadout::Lead:
        {
            // High salute, then a short acknowledgement from the suit.
            const float Salute = Beat(.04f, .37f, .72f);
            const float Answer = Beat(.59f, .72f, .87f);
            return {{-6, 26, -12 + 10 * Salute}, {14 + 23 * Salute, 68, 25 * Salute},
                {19 * Salute, -9 * Salute, 9 * Salute - 7 * Answer}, -12 * Salute, 8 * Answer, Salute};
        }
        case EDreyLoadout::Scout:
        {
            // One springy dip per cycle. Both ends meet at the same braced pose.
            const float Dip = Beat(0.f, .38f, .77f);
            const float Bounce = Beat(.45f, .73f, 1.f);
            return {{-5, 24 + 5 * Bounce, -9 - 6 * Dip}, {5 - 16 * Dip + 7 * Bounce, 73, -18 * Dip},
                {9 * Dip, -7 * Dip, -14 * Dip + 4 * Bounce}, 6 * Dip, 5 * Dip - 3 * Bounce, .6f * Dip};
        }
        case EDreyLoadout::Heavy:
        {
            // Settle into a low brace by halfway, then heave both shoulders up.
            const float Brace = Beat(0.f, .31f, .5f);
            const float Heave = Beat(.5f, .71f, .91f);
            return {{-8 - 7 * Brace, 25, -19 - 5 * Brace + 17 * Heave},
                {-9 - 10 * Brace + 26 * Heave, 76 - 12 * Brace, 14 * Brace - 15 * Heave},
                {14 * Brace, -7 * Brace, -9 * Brace + 4 * Heave}, 15 * Brace - 10 * Heave,
                5 + 8 * Brace - 9 * Heave, .75f * Brace};
        }
        case EDreyLoadout::Medic:
        {
            // Sweep the open palm upward, following it with the helmet.
            const float Scan = Beat(.02f, .45f, .86f);
            const float Lift = Beat(.18f, .62f, .88f);
            return {{-4, 25, -16 + 5 * Lift}, {8 + 10 * Lift, 58, -32 * Scan},
                {21 * Scan, -5 * Lift, 20 * Lift - 8 * Scan}, -9 * Scan, 11 * Scan, Scan};
        }
        }
        return {};
    }

    void TurnSuit(FCompactPose& Pose, FName Name, const FVector& Axis, float Degrees)
    {
        const auto Bone = CrewBone(Pose, Name);
        if (Pose.IsValidIndex(Bone))
        {
            const FVector LocalAxis = CrewParentFrame(Pose, Bone).GetRotation().UnrotateVector(Axis);
            Pose[Bone].SetRotation(FQuat(LocalAxis, FMath::DegreesToRadians(Degrees)) * Pose[Bone].GetRotation());
        }
    }

    void PoseGear(FCompactPose& Pose, EDreyLoadout Kit, float Blend, float ViewPitch, float PulseKick,
        float ReloadProgress, float ReloadWeight)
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
        FQuat Grip = FRotator(Pitch, 90.f - P.CarryYaw * (1.f - Blend), 0).Quaternion();
        const FReloadMotion Motion = ReloadWeight > 0.f ? ReloadMotion(Kit, ReloadProgress) : FReloadMotion{};
        if (ReloadWeight > 0.f)
        {
            TurnSuit(Pose, TEXT("spine_03"), FVector::UpVector, Motion.Turn * ReloadWeight);
            TurnSuit(Pose, TEXT("neck_01"), FVector::ForwardVector, -Motion.Nod * ReloadWeight);
            Grip = FQuat::Slerp(Grip, Motion.Grip.Quaternion(), ReloadWeight);
        }
        const FVector Shoulder = CrewParentFrame(Pose, Arm).TransformPosition(Pose[Arm].GetTranslation());
        const FQuat Lift(FVector::ForwardVector, FMath::DegreesToRadians(.65f * ViewPitch * Blend));
        // Clear the right shoulder pad when viewed over the crew member's back.
        const float Side = FMath::Lerp(P.Inset, Kit == EDreyLoadout::Heavy ? -16.f : -10.f, Blend);
        const float Drop = FMath::Lerp(P.Drop + 8.f, Kit == EDreyLoadout::Heavy ? 1.f : 3.f, Blend);
        FVector Wrist = Shoulder + FVector(Side, 0, -Drop)
            + Lift.RotateVector(FVector(0, P.Reach - .65f * Kick, 0));
        // The supporting arm reaches furthest. If it runs out of span, draw
        // the prop back with that hand so neither glove detaches at steep pitch.
        FVector Support = Grip.RotateVector(Kit == EDreyLoadout::Heavy ?
            FVector(12, -16, 1) : FVector(14, -13, 1));
        FQuat Palm = Grip;
        const float Open = Motion.OpenPalm * ReloadWeight;
        if (ReloadWeight > 0.f)
        {
            Wrist = FMath::Lerp(Wrist, Shoulder + Motion.Wrist, ReloadWeight);
            Support += Motion.Sweep * ReloadWeight;
            Palm = Grip * FQuat(FVector::ForwardVector, 1.2 * Open);
        }
        const FVector Left = ReachGrip(Pose, false, Wrist + Support, Palm, .45f + .5f * Open);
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
        for (int32 FingerIndex = 0; FingerIndex < int32(UE_ARRAY_COUNT(Fingers)); ++FingerIndex)
        {
            const auto& Finger = Fingers[FingerIndex];
            const float CurlWeight = FingerIndex < 4 ? 1.f : 1.f - Open;
            for (int32 I = 0; I < 3; ++I)
            {
                const auto Joint = CrewBone(Pose, Finger[I]);
                if (!Pose.IsValidIndex(Joint)) break;
                const FQuat Curl(FVector::UpVector, (I == 1 ? -.85 : -.48) * CurlWeight);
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
        TurnSuit(Pose, TEXT("spine_01"), FVector::ForwardVector, -24.f * Tuck);
        TurnSuit(Pose, TEXT("spine_03"), FVector::ForwardVector, -23.f * Tuck);
        TurnSuit(Pose, TEXT("spine_05"), FVector::ForwardVector, -18.f * Tuck);
        TurnSuit(Pose, TEXT("neck_01"), FVector::ForwardVector, -22.f * Tuck);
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
        float KickProgress = 1.f;
        float FittingTime = -1.f;
        EDreyLoadout Loadout = EDreyLoadout::Lead;
        float Blend = 0.f;
        float ViewPitch = 0.f;
        float PulseKick = 0.f;
        float ReloadProgress = 0.f;
        float ReloadWeight = 0.f;

        virtual bool Evaluate(FPoseContext& Output) override
        {
            if (!FAnimSingleNodeInstanceProxy::Evaluate(Output))
            {
                return false;
            }

            if (FittingTime >= 0.f)
            {
                // Keep the idle clip's planted feet. Shift the upper body's balance,
                // then let the helmet follow the prop as it rises and settles.
                const float Sway = FMath::Sin(.96f * FittingTime);
                const float Beat = FMath::Fmod(FittingTime, 9.6f);
                const float Lift = FMath::SmoothStep(1.65f, 2.72f, Beat) * (1.f - FMath::SmoothStep(3.72f, 4.71f, Beat));
                const float Nod = FMath::SmoothStep(1.48f, 2.31f, Beat) * (1.f - FMath::SmoothStep(3.54f, 4.49f, Beat));
                TurnSuit(Output.Pose, TEXT("spine_01"), FVector::RightVector, 4.f * Sway);
                TurnSuit(Output.Pose, TEXT("spine_04"), FVector::RightVector, -2.f * Sway);
                TurnSuit(Output.Pose, TEXT("spine_03"), FVector::UpVector, 3.f * Sway - 4.f * Lift);
                TurnSuit(Output.Pose, TEXT("neck_01"), FVector::ForwardVector, -21.f * Nod);
                TurnSuit(Output.Pose, TEXT("head"), FVector::UpVector, 5.f * FMath::Sin(1.37f * FittingTime) - 8.f * Nod);
                const float Carry = .055f + .035f * Sway + (Loadout == EDreyLoadout::Heavy ? .16f : .20f) * Lift;
                PoseGear(Output.Pose, Loadout, Carry, 1.f, 0, 0, 0);
                return true;
            }
            if (KickProgress > 0.f && KickProgress < 1.f)
            {
                // Chamber the right knee, extend the boot at contact, then settle into the gait.
                const float Weight = FMath::SmoothStep(0.f, .23f, KickProgress) *
                    (1.f - FMath::SmoothStep(.53f, 1.f, KickProgress));
                const float Reach = FMath::SmoothStep(.15f, .35f, KickProgress) *
                    (1.f - FMath::SmoothStep(.45f, .76f, KickProgress));
                TurnSuit(Output.Pose, TEXT("spine_01"), FVector::ForwardVector, 12.f * Weight);
                PoseLimb(Output.Pose, TEXT("thigh_r"), TEXT("calf_r"), TEXT("foot_r"),
                    FVector(-.05, 1, -.12 - .22 * Reach), FVector(0, -.45 + 1.35 * Reach, -1 + .4 * Reach), Weight);
            }
            PoseGear(Output.Pose, Loadout, Blend, ViewPitch, PulseKick, ReloadProgress, ReloadWeight);
            if (RollProgress > 0.f && RollProgress < 1.f)
            {
                PoseRoll(Output.Pose, RollDirection, RollProgress);
            }
            return true;
        }
    };
}

void UDreyCrewAnimInstance::SetKickPose(float Progress)
{
    GetProxyOnGameThread<FCrewAnimProxy>().KickProgress = Progress;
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

void UDreyCrewAnimInstance::SetCombatPose(EDreyLoadout Kit, float Weight, float Pitch, float Kick,
    float ReloadProgress, float ReloadWeight)
{
    auto& Proxy = GetProxyOnGameThread<FCrewAnimProxy>();
    Proxy.Loadout = Kit;
    Proxy.Blend = Weight;
    Proxy.ViewPitch = Pitch;
    Proxy.PulseKick = Kick;
    Proxy.ReloadProgress = ReloadProgress;
    Proxy.ReloadWeight = ReloadWeight;
}

void UDreyCrewAnimInstance::SetFittingPose(EDreyLoadout Kit, float Seconds)
{
    auto& Proxy = GetProxyOnGameThread<FCrewAnimProxy>();
    Proxy.Loadout = Kit;
    Proxy.FittingTime = Seconds;
}
