#include "OrbitalStage.h"

#include "DreyCrewAnimInstance.h"
#include "DreyCrewComponent.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"

namespace Orbital
{
    namespace
    {
        // Each set shares the same axes: +X into the shot, +Y screen right, +Z up.
        const FVector BayOrigin(0, 5000, 0);
        const FVector FittingOrigin(0, -5000, 0);
        const FVector FlightOrigin(0, 20000, 0);
        const FLinearColor WorkLight(1.f, .31f, .064f);
        const FLinearColor Rim(.29f, .65f, 1.f);
        const FLinearColor Ready(.17f, 1.f, .64f);
        const FRotator Vertical = FRotationMatrix::MakeFromXY(FVector::RightVector, FVector::UpVector).Rotator();
        constexpr double BoardFocus = 1443.24; // 1600 px at 58 degrees horizontal FOV.
        constexpr double PodHeight = 340.;
        constexpr double FlightScale = PodHeight / 260.;
        constexpr double SillHeight = 24.;
        const FVector BayEye(-841, 0, 126);

        // Fan the capsules towards the lens. Equipment and animation share the same
        // local coordinate system, with +X pointing out through the open doorway.
        struct FPod
        {
            FVector Floor;
            FRotator Facing;

            explicit FPod(int32 Index)
            {
                const double Y = (PodCentres[Index]-800)*1025/BoardFocus;
                Floor = {184, Y, SillHeight};
                Facing = FRotator(0, 180+FMath::RadiansToDegrees(FMath::Atan2(Y, 1025.)), 0);
            }

            FVector Place(double X, double Y, double Z) const
            {
                return Floor + Facing.RotateVector({X, Y, Z});
            }

            void Hatch(UStaticMeshComponent& Door, double Open) const
            {
                // A short outward release clears the gasket before the hinge swings.
                const double Release = FMath::SmoothStep(0., .28, Open);
                const FRotator Swing(0, -90*FMath::SmoothStep(.12, 1., Open), 0);
                const FVector Hinge(85, -56, 0);
                const FVector Offset = Hinge - Swing.RotateVector(Hinge) + FVector(17*Release, -45*Open, -.2*PodHeight);
                Door.SetRelativeLocationAndRotation(BayOrigin + Floor + Facing.RotateVector(Offset), Facing+Swing);
            }

            void BoardPilot(USkeletalMeshComponent& Pilot, double Time) const
            {
                // A_Board keys the limbs in place. Time is measured from the start
                // of the step, after a brief turn from facing the camera.
                const double FacePod = FMath::SmoothStep(-.45, 0., Time);
                const double Step = FMath::SmoothStep(.20, 1.15, Time);
                const double Lift = FMath::SmoothStep(.57, 1.02, Time);
                const double Pivot = FMath::SmoothStep(1.15, 1.80, Time);
                const double Sit = FMath::SmoothStep(1.80, 2.45, Time);
                const FVector Root = Place(124-76*Step-43*Sit, 0, (Lift-1)*SillHeight);
                const FRotator Pose(0, Facing.Yaw-90+180*(FacePod+Pivot), 0);
                Pilot.SetRelativeLocationAndRotation(BayOrigin+Root, Pose);
            }
        };

        template<class T>
        T* OptionalAsset(const FString& Path)
        {
            if (!FPackageName::DoesPackageExist(Path)) return nullptr;
            return LoadObject<T>(nullptr, *(Path + TEXT(".") + FPackageName::GetShortName(Path)));
        }

        template<class T>
        T* Part(ACameraActor& Set, USceneComponent* Parent = nullptr)
        {
            auto* Piece = NewObject<T>(&Set, NAME_None, RF_Transient);
            Piece->SetupAttachment(Parent ? Parent : Set.GetRootComponent());
            Piece->SetMobility(EComponentMobility::Movable);
            if constexpr (TIsDerivedFrom<T, UPrimitiveComponent>::Value)
            {
                Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Piece->SetGenerateOverlapEvents(false);
                Piece->SetCanEverAffectNavigation(false);
            }
            return Piece;
        }

        // All geometry is authored in cm. The shared Frontier meshes are floor-centred.
        struct FAssembly
        {
            ACameraActor& Set;
            UStaticMesh* Plane;
            double ScaleFactor = 1;
            FVector Origin = FVector::ZeroVector;
            UStaticMesh* Box = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
            UStaticMesh* Tube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
            UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
            UMaterialInterface* Steel = Material(TEXT("Hull"));
            UMaterialInterface* Glow = LoadObject<UMaterialInterface>(nullptr,
                TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
            UMaterialInterface* Horizon = Material(TEXT("Horizon"));
            UMaterialInterface* Mist = Material(TEXT("Vapour"));

            static UMaterialInterface* Material(const TCHAR* Effect)
            {
                return OptionalAsset<UMaterialInterface>(FString(TEXT("/Game/Orbital/Art/M_Orbit")) + Effect);
            }

            UStaticMeshComponent* Add(UStaticMesh* Mesh, FVector At, FVector Scale, FRotator Facing,
                UMaterialInterface* Surface = nullptr, USceneComponent* Parent = nullptr) const
            {
                if (!Mesh) return nullptr;
                auto* Piece = Part<UStaticMeshComponent>(Set, Parent);
                Piece->SetStaticMesh(Mesh);
                Piece->SetRelativeLocationAndRotation((Parent ? FVector::ZeroVector : Origin) + At*ScaleFactor, Facing);
                Piece->SetRelativeScale3D(Scale*ScaleFactor);
                if (Surface) Piece->SetMaterial(0, Surface);
                Piece->SetCastShadow(Mesh != Plane && Surface != Glow);
                Piece->RegisterComponent();
                return Piece;
            }

            UStaticMeshComponent* Frontier(const TCHAR* Name, FVector At, double Height, double Yaw = 180,
                double Width = 0, USceneComponent* Parent = nullptr) const
            {
                auto* Mesh = OptionalAsset<UStaticMesh>(FString(TEXT("/Game/Frontier/SM_")) + Name);
                if (!Mesh) return nullptr;
                const FVector Size = Mesh->GetBoundingBox().GetSize();
                if (Size.GetMin() < UE_SMALL_NUMBER) return nullptr;
                FVector Scale(Height / Size.Z);
                if (Width > 0) Scale.X = Scale.Y = Width / FMath::Max(Size.X, Size.Y);
                return Add(Mesh, At, Scale, FRotator(0, Yaw, 0), nullptr, Parent);
            }

            void Plate(FVector At, FVector Size, FRotator Angle = FRotator::ZeroRotator) const
            {
                Add(Box, At, Size / 100, Angle, Steel);
            }

            UStaticMeshComponent* Strip(FVector At, FVector Size, FLinearColor Colour) const
            {
                auto* Lamp = Add(Box, At, Size / 100, FRotator::ZeroRotator, Glow);
                Lamp->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(Colour));
                return Lamp;
            }

            UPointLightComponent* Light(FVector At, FLinearColor Colour, float Power, float Reach,
                float Radius, bool bShadow = false, USceneComponent* Parent = nullptr) const
            {
                auto* Lamp = Part<UPointLightComponent>(Set, Parent);
                Lamp->SetRelativeLocation((Parent ? FVector::ZeroVector : Origin) + At*ScaleFactor);
                Lamp->SetIntensityUnits(ELightUnits::Candelas);
                Lamp->SetLightColor(Colour);
                Lamp->SetAttenuationRadius(Reach*ScaleFactor);
                Lamp->SetSourceRadius(Radius*ScaleFactor);
                Lamp->SetIntensity(Power*FMath::Square(ScaleFactor));
                Lamp->SetCastShadows(bShadow);
                if (bShadow)
                {
                    Lamp->ContactShadowLengthInWS = true;
                    Lamp->ContactShadowLength = 6;
                }
                Lamp->RegisterComponent();
                return Lamp;
            }

            void BulkheadLamp(FVector At) const
            {
                auto* Mesh = OptionalAsset<UStaticMesh>(TEXT("/Game/DerelictCorridor/Assets/Fab/Megascans/3D/")
                    TEXT("Ind_Ware_Light_Bulkhead_Metal_Caged_01/SM_Ind_Ware_Light_Bulkhead_Metal_Caged_01_B"));
                auto* Glass = OptionalAsset<UMaterialInterface>(TEXT("/Game/Blackpine/Remnants/M_CagedGlass"));
                if (Mesh && Glass)
                {
                    auto* Cage = Part<UStaticMeshComponent>(Set);
                    Cage->bDisallowNanite = true;
                    Cage->SetStaticMesh(Mesh);
                    Cage->SetMaterial(1, Glass);
                    Cage->SetRelativeLocationAndRotation(Origin + At*ScaleFactor, FRotator(0, 90, 0));
                    Cage->SetRelativeScale3D(FVector(1.52*ScaleFactor));
                    Cage->RegisterComponent();
                }
                else
                {
                    Strip(At, {9, 14, 23}, WorkLight*8);
                }
                Light(At-FVector(27, 0, 0), WorkLight, 5.8f, 194, 8);
            }

            // Raked mullions, pressure sill, service conduits and recessed deck joints.
            void Room(double Back, double Sill, double Lintel) const
            {
                Add(Plane, {Back+160, 0, Sill}, {16, 7, 1}, Vertical, Horizon);
                Plate({Back, 0, Sill*.5}, {28, 1240, Sill});
                Plate({Back, 0, Lintel+100}, {28, 1240, 200});
                for (double H : {Sill, Lintel})
                {
                    Plate({Back-16, 0, H}, {34, 1240, 10});
                    Plate({Back-33, 0, H-4}, {7, 1240, 4});
                    Plate({Back-34, 0, H+5}, {4, 1240, 2});
                }
                Plate({-70, 0, Lintel+88}, {1360, 1240, 20});
                for (int32 I = -3; I <= 3; ++I)
                {
                    Plate({0, 150.*I, -4}, {1180, 149, 8});
                }
                for (const double S : {-1., 1.})
                {
                    Plate({0, S*526, 235}, {1180, 40, 500});
                    Plate({Back-20, S*464, (Sill+Lintel)*.5}, {53, 232, Lintel-Sill+12}, FRotator(0, 0, S*23));
                    for (double Y : {138., 278.})
                    {
                        const FRotator Rake(0, 0, S*17);
                        Plate({Back-20, S*Y, (Sill+Lintel)*.5}, {27, 13, Lintel-Sill+18}, Rake);
                        Plate({Back-33, S*Y, (Sill+Lintel)*.5}, {5, 8, Lintel-Sill+18}, Rake);
                    }
                    Plate({Back-25, S*413, Sill*.5}, {85, 92, Sill+40});
                    // Telescopic pressure struts with a pair of collars on the polished ram.
                    const FRotator Brace(0, 0, S*26);
                    const FVector Leg(Back-106, S*296, Sill*.56);
                    Add(Tube, Leg, {.16, .16, Sill*.98/100}, Brace, Steel);
                    for (const double Offset : {-.31, .31})
                    {
                        Add(Tube, Leg + Brace.RotateVector({0,0,Sill*Offset}),
                            {.25, .25, Sill*.40/100}, Brace, Steel);
                        Add(Tube, Leg + Brace.RotateVector({0,0,Sill*Offset*.42}), {.31,.31,.064}, Brace, Steel);
                    }
                    for (const double Offset : {0., 33., 70.})
                    {
                        Add(Tube, {Back-250, S*(354+Offset), Lintel+20}, {.29, .29, 7},
                            FRotator(90, 0, 0), Steel);
                    }
                    for (int32 I = 0; I < 4; ++I)
                    {
                        const double X = Back-122-I*150;
                        Plate({X, S*345, Lintel+23}, {25, 258, 49});
                        Plate({X, S*477, Sill*.5}, {20, 65, Sill});
                        Strip({X, S*463, 27}, {25, 10, 2}, WorkLight*4);
                    }
                    const FVector Lamp(Back-113, S*346, Lintel-68);
                    Plate(Lamp + FVector(12, 0, 0), {22, 33, 88});
                    BulkheadLamp(Lamp);
                    if (auto* Cables = OptionalAsset<UStaticMesh>(TEXT("/Game/Laboratory/StaticMeshes/SM_wires")))
                    {
                        const FRotator Angle(0, 0, S*6);
                        const FVector Rack(Back-138, S*359, Lintel-8);
                        Add(Cables, Rack-Angle.RotateVector(Cables->GetBoundingBox().GetCenter()*.55),
                            FVector(.55), Angle);
                    }
                    // Narrow glancing pools keep the rear wall dark under the additive chart.
                    Light({Back-198, S*224, Lintel-35}, Rim, 26, 278, 19);
                }
            }

            UStaticMeshComponent* Bridge() const
            {
                auto* Galaxy = Material(TEXT("Galaxy"));
                auto* Track = Material(TEXT("Track"));
                auto* Moon = Material(TEXT("Moon"));
                if (!Galaxy || !Track || !Moon || !Frontier(TEXT("Table"), {0, 0, 0}, 101, 180, 339)) return nullptr;
                Room(355, 280, 407);
                for (const double S : {-1., 1.})
                {
                    Frontier(TEXT("LifeSupport"), {271, S*347, 35}, 130, 180+S*8);
                    Frontier(TEXT("Console"), {105, S*304, 0}, 127, 180+S*47);
                    Strip({-54, S*243, 1}, {115, 2, 1}, WorkLight*3);
                    Light({-38, S*258, 152}, WorkLight, 18, 296, 15);
                }
                Frontier(TEXT("Trolley"), {-95, -244, 0}, 83, 152);
                const FVector Centre(0, 0, 182);
                Add(Plane, Centre, {3.74, 3.74, 1}, FRotator(19, 0, -9), Galaxy);
                Add(Plane, Centre, {3.32, 4.12, 1}, FRotator(13, 0, 6), Track);
                Add(Plane, Centre, {3.73, 3.10, 1}, FRotator(23, 0, -9), Track);
                for (double Diameter : {.75, 1.22, 2.55})
                {
                    Add(Plane, {0, 0, 102}, {Diameter, Diameter, 1}, FRotator::ZeroRotator, Track);
                }
                Add(Plane, {0, 90, 102}, {.36, .36, 1}, FRotator::ZeroRotator, Track);
                Add(Plane, {0, 0, 131}, {2.1, 1.3, 1}, Vertical, Mist);
                Strip({0, 90, 137}, {.42, .42, 70}, WorkLight*3);
                for (double Y : {0., 90.})
                {
                    auto* Source = Add(Tube, {0, Y, 103}, {.073, .073, .012}, FRotator::ZeroRotator, Glow);
                    Source->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(WorkLight)*16);
                }
                Light({0, 0, 131}, WorkLight, 5, 169, 9);
                Light({-237, -104, 279}, Rim, 107, 530, 44, true);
                Light({-260, 70, 54}, WorkLight, 13, 260, 16);
                // The physical globe sits beneath the same 1032 x 408 target as the original board.
                return Add(Sphere, {0, 90, 183.3}, {.20, .20, .20}, FRotator::ZeroRotator, Moon);
            }


            USkeletalMeshComponent* Suit(int32 Index, UAnimSequence* Idle) const
            {
                const TCHAR* Names[] = {TEXT("Ash"), TEXT("Finch"), TEXT("Rook"), TEXT("Pip")};
                auto* Body = OptionalAsset<USkeletalMesh>(FString(TEXT("/Game/Frontier/SK_")) + Names[Index]);
                const bool bOriginal = !Body;
                if (!Body) Body = OptionalAsset<USkeletalMesh>(TEXT("/Game/RetroFuturisticSoldier/Meshes/SKM_Soldier_Manny"));
                if (!Body || !Idle) return nullptr;

                auto* Suit = Part<USkeletalMeshComponent>(Set);
                Suit->SetSkeletalMeshAsset(Body);
                FPod(Index).BoardPilot(*Suit, -.45);
                Suit->RegisterComponent();
                if (bOriginal)
                {
                    auto* Base = OptionalAsset<UMaterialInterface>(TEXT("/Game/RetroFuturisticSoldier/DemoAssets/Materials/MI_Soldier_10"));
                    const FLinearColor Paint[] = {{.67f, .116f, .028f}, {.16f, .30f, .075f}, {.72f, .44f, .03f}, {.78f, .76f, .69f}};
                    if (auto* Mat = Suit->CreateDynamicMaterialInstance(0, Base))
                    {
                        Mat->SetVectorParameterValue(TEXT("PrimaryColor"), Paint[Index]);
                        Mat->SetVectorParameterValue(TEXT("FabricColor"), FLinearColor(.036f, .043f, .049f));
                        Mat->SetScalarParameterValue(TEXT("EmissionStrength"), .42f);
                    }
                }
                Suit->PlayAnimation(Idle, true);
                Suit->SetPosition(Idle->GetPlayLength() * .236f * Index, false);
                return Suit;
            }

            void Hangar() const
            {
                // The well lip sits below the 24 cm boarding step.
                Plate({-257, 0, -7}, {743, 1190, 12});
                for (int32 I = -4; I <= 4; ++I)
                {
                    Plate({-91, I*125., -4}, {301, 124, 8});
                    Strip({-28, I*125., .24}, {1.7, 31, .48}, WorkLight*2);
                }
                for (double S : {-1., 1.})
                {
                    Frontier(TEXT("Locker"), {209, S*533, 0}, 219, 180 + S*38);
                    Light({-90, S*376, 238}, WorkLight, 40, 397, 28);
                    Light({283, S*271, 344}, Rim, 121, 544, 47);
                    Add(Plane, {38, S*260, 23}, {3.2, 2.1, 1}, Vertical, Mist);
                }
                Light({-213, -141, 331}, FLinearColor(1.f, .88f, .75f), 137, 749, 54, true);
                Light({-225, 244, 161}, Rim, 102, 570, 42);
            }

            UStaticMeshComponent* LaunchWell(const FPod& Pod) const
            {
                auto* Shell = OptionalAsset<UStaticMesh>(TEXT("/Game/Frontier/SM_PodShell"));
                auto* Door = OptionalAsset<UStaticMesh>(TEXT("/Game/Frontier/SM_PodHatch"));
                if (!Shell || !Door || Shell->GetBoundingBox().GetSize().Z < UE_SMALL_NUMBER) return nullptr;
                const FVector Scale(PodHeight / Shell->GetBoundingBox().GetSize().Z);
                const FVector Base = Pod.Place(0, 0, -.2*PodHeight);
                Add(Shell, Base, Scale, Pod.Facing);
                auto* Hatch = Add(Door, Base, Scale, Pod.Facing);
                Pod.Hatch(*Hatch, 1.);
                Frontier(TEXT("Cradle"), Pod.Place(0, 0, -96), 115, Pod.Facing.Yaw, 247);
                constexpr double Lip = 86.; // Leave 38 cm from the standing pilot for the first step.
                Plate(Pod.Place(Lip-71, 0, -3), {142, 111, 6}, Pod.Facing);
                Plate(Pod.Place(-68, 0, 102), {5, 113, 206}, Pod.Facing);
                // End the headliner at the recessed jamb, behind the curved door.
                Plate(Pod.Place(-14, 0, 206.25), {108, 111, 4}, Pod.Facing);
                Plate(Pod.Place(Lip-20, 0, -15), {40, 111, 18}, Pod.Facing);
                // Cushion is 37 cm above the seat pivot. The plinth brings it to
                // 44 cm above the floor, matching the seated pose in A_Board.
                Plate(Pod.Place(-8, 0, 4), {85, 78, 8}, Pod.Facing);
                auto* Chair = Frontier(TEXT("Seat"), Pod.Place(-14, 0, 7), 145, Pod.Facing.Yaw);
                if (!Chair) return nullptr;
                const FVector Size = Chair->GetRelativeScale3D();
                Chair->SetRelativeScale3D({Size.X*.78, Size.Y, Size.Z});
                for (double Side : {-1., 1.})
                {
                    Add(Box, Pod.Place(44, Side*51, 116), {.025, .018, 1.21}, Pod.Facing, Glow)
                        ->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(Rim)*2);
                }
                Add(Box, Pod.Place(Lip, 0, -4), {.02, .73, .016}, Pod.Facing, Glow)
                    ->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(WorkLight)*5);
                Light(Pod.Place(54, 0, 180), FLinearColor(.63f, .82f, 1.f), 14, 209, 18);
                Light(Pod.Place(197, 0, 113), FLinearColor(.79f, .87f, 1.f), 10, 295, 24);
                return Hatch;
            }

            // Separate fitting stall lets the local suit stay in view while roles change.
            void FittingRoom() const
            {
                Plate({0, 0, -7}, {820, 1000, 12});
                Plate({242, 0, 173}, {24, 960, 397});
                for (double S : {-1., 1.})
                {
                    const double Y = -97+S*131;
                    Plate({198, Y, 121}, {53, 14, 261});
                    Plate({175, Y, 128}, {17, 26, 165});
                    Strip({165, Y, 124}, {2.4, 2, 124}, Rim*4);
                    Light({88, Y-S*38, 141}, FLinearColor(.70f, .84f, 1.f), 17, 237, 28);
                    Frontier(TEXT("Locker"), {166, Y+S*54, 0}, 205, 180+S*7);
                }
                Add(Tube, {0, -97, -4}, {1.51, 1.51, .08}, FRotator::ZeroRotator, Steel);
                Light({-147, -182, 242}, FLinearColor(1.f, .965f, .925f), 62, 509, 53, true);
                Light({-126, 62, 106}, FLinearColor(.82f, .90f, 1.f), 19, 365, 41);
                Light({65, -167, 182}, FLinearColor(1.f, .79f, .59f), 12, 176, 29);
                Light({-85, -140, 49}, FLinearColor(.81f, .90f, 1.f), 9, 157, 26);
            }

            USceneComponent* FlightPod() const
            {
                auto* Wake = Material(TEXT("Wake"));
                if (!Wake) return nullptr;
                auto* Frame = Part<USceneComponent>(Set);
                Frame->SetRelativeLocation(Origin);
                Frame->RegisterComponent();
                if (!Frontier(TEXT("DropPod"), FVector::ZeroVector, PodHeight/FlightScale, 0, 0, Frame)) return nullptr;
                Add(Plane, {-13, 0, 422}, {9.4, 3.45, 1}, FRotator(90, 0, 0), Wake, Frame);
                Light({42, 0, -64}, FLinearColor(1.f, .19f, .035f), 73, 248, 31, false, Frame);
                Light({208, -178, 206}, FLinearColor(1.f, .71f, .48f), 246, 644, 67, false, Frame);
                Light({137, 166, 68}, Rim, 55, 531, 51, false, Frame);
                return Frame;
            }
        };
    }

    void FStage::Build(AOrbitalController& Player)
    {
        if (!FApp::CanEverRender() || !Player.GetLocalPlayer()) return;
        FActorSpawnParameters Spawn;
        Spawn.ObjectFlags |= RF_Transient;
        auto* Set = Player.GetWorld()->SpawnActor<ACameraActor>(Spawn);
        if (!Set) return;
        FAssembly Rig{*Set, Player.ProjectionPlane};
        if (!Rig.Box || !Rig.Tube || !Rig.Plane || !Rig.Sphere || !Rig.Glow || !Rig.Steel || !Rig.Horizon || !Rig.Mist)
        {
            Set->Destroy();
            UE_LOG(LogTemp, Display, TEXT("Orbital set unavailable, using original artwork"));
            return;
        }

        Camera = Set;
        auto* Lens = Set->GetCameraComponent();
        Lens->SetFieldOfView(58);
        Lens->SetAspectRatio(16.f / 9.f);
        Lens->SetConstraintAspectRatio(true);
        auto& Post = Lens->PostProcessSettings;
        Post.bOverride_AutoExposureMethod = true;
        Post.AutoExposureMethod = AEM_Manual;
        Post.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
        Post.AutoExposureApplyPhysicalCameraExposure = false;
        Post.bOverride_AutoExposureBias = true;
        Post.AutoExposureBias = -.72f;
        Post.bOverride_VignetteIntensity = true;
        Post.VignetteIntensity = .47f;
        Post.bOverride_BloomIntensity = true;
        Post.BloomIntensity = .62f;
        Post.bOverride_MotionBlurAmount = true;
        Post.MotionBlurAmount = .16f;
        Lens->SetWorldLocationAndRotation({-560, 0, 180}, FRotator(-1.33, 0, 0));

        Moon = Rig.Bridge();
        bBridgeBuilt = Moon.IsValid();
        Rig.Origin = BayOrigin;
        Rig.Hangar();
        FAssembly Well = Rig;
        Well.ScaleFactor = 1.3;
        Well.Room(425, 274, 373);
        Idle.Reset(OptionalAsset<UAnimSequence>(TEXT("/Game/RetroFuturisticSoldier/Anims/Unarmed/MM_Idle")));
        Board.Reset(OptionalAsset<UAnimSequence>(TEXT("/Game/Frontier/A_Board")));
        bBayBuilt = true;
        for (int32 I = 0; I < AOrbitalGameState::Capacity; ++I)
        {
            const FPod Pod(I);
            Crew[I] = Rig.Suit(I, Idle.Get());
            Hatches[I] = Rig.LaunchWell(Pod);
            Rig.Plate(Pod.Place(0, 0, 277), {32, 69, 16}, Pod.Facing);
            Signals[I] = Rig.Strip(Pod.Place(22, 0, 277), {5, 40, 4}, WorkLight);
            Beacons[I] = Rig.Light(Pod.Place(63, 0, 263), WorkLight, 15, 192, 15);
            bBayBuilt &= Hatches[I].IsValid() && Crew[I].IsValid();
        }

        Rig.Origin = FittingOrigin;
        Rig.FittingRoom();
        Rig.Origin = FlightOrigin;
        Rig.ScaleFactor = FlightScale;
        if (auto* Valley = Rig.Material(TEXT("Valley")))
        {
            Rig.Add(Rig.Plane, {5200, 0, 0}, {66, 37.125, 1}, Vertical, Valley);
            Rig.Add(Rig.Plane, {1930, -328, 456}, {18, 17, 1}, Vertical, Rig.Mist);
            Rig.Add(Rig.Plane, {1160, 513, -221}, {10, 9, 1}, Vertical, Rig.Mist);
            Rig.Add(Rig.Plane, {570, -319, -94}, {7, 3.6, 1}, Vertical, Rig.Mist);
            bFlightBuilt = true;
            for (auto& Capsule : Capsules)
            {
                Capsule = Rig.FlightPod();
                bFlightBuilt &= Capsule.IsValid();
            }
        }
        UE_LOG(LogTemp, Display, TEXT("Orbital 3D bridge=%d bay=%d flight=%d boarding=%d"), bBridgeBuilt, bBayBuilt, bFlightBuilt, Board.IsValid());
    }

    bool FStage::CanShow(EOrbitalPhase Phase) const
    {
        if (!Camera.IsValid()) return false;
        if (Phase == EOrbitalPhase::Chart) return bBridgeBuilt;
        return Phase == EOrbitalPhase::Bay ? bBayBuilt : bFlightBuilt;
    }

    bool FStage::IsBoarding(const AOrbitalGameState& State)
    {
        return State.Phase == EOrbitalPhase::Descent &&
            State.LandAt - State.GetServerWorldTimeSeconds() > State.DropSeconds;
    }

    void FStage::UpdateFitting(const FOrbitalSeat& Seat, int32 Slot, double Now, bool bCut)
    {
        // Use a separate rig so a launch while this panel is open leaves every
        // boarding pilot empty-handed and in position, including on remote clients.
        auto* Pilot = FittingPilot.Get();
        if (!Pilot)
        {
            Pilot = Part<USkeletalMeshComponent>(*Camera.Get());
            Pilot->SetSkeletalMeshAsset(Crew[Slot]->GetSkeletalMeshAsset());
            Pilot->RegisterComponent();
            FittingPilot = Pilot;
            FittingProp = UDreyCrewComponent::AttachProp(*Pilot);
            FittingMedicPouch = UDreyCrewComponent::AttachMedicPouch(*Pilot);
        }
        if (bCut || Slot != FittingSlot)
        {
            Camera->GetCameraComponent()->SetWorldLocationAndRotation(FittingOrigin + FVector(-405, 0, 98), FRotator(-.7, 0, 0));
            Pilot->SetSkeletalMeshAsset(Crew[Slot]->GetSkeletalMeshAsset());
            Pilot->SetAnimInstanceClass(UDreyCrewAnimInstance::StaticClass());
            if (auto* Node = Pilot->GetSingleNodeInstance())
            {
                Node->SetAnimationAsset(Idle.Get(), true);
                Node->SetPlaying(true);
            }
            Pilot->SetVisibility(true, true);
            Pilot->SetComponentTickEnabled(true);
            FittingStart = Now;
        }
        if (FittingSlot != Slot || FittingRole != Seat.Loadout)
        {
            FittingSlot = Slot;
            FittingRole = Seat.Loadout;
            if (FittingProp.IsValid() && FittingMedicPouch.IsValid())
            {
                UDreyCrewComponent::Equip(*FittingProp.Get(), *FittingMedicPouch.Get(), Slot, Seat.Loadout);
                FittingProp->PrestreamTextures(12.f, true);
            }
        }
        const double Seconds = FMath::Max(0., Now - FittingStart);
        // Turn the plinth far enough to show the marking on the Medic's thigh pouch.
        const double TargetYaw = Seat.Loadout == EDreyLoadout::Medic ? 35. : 57.;
        const double Yaw = TargetYaw + 7*FMath::Sin(.42*Seconds);
        const double Facing = bCut ? Yaw : FMath::FInterpTo(Pilot->GetRelativeRotation().Yaw, Yaw,
            Pilot->GetWorld()->GetDeltaSeconds(), 5.);
        Pilot->SetRelativeLocationAndRotation(FittingOrigin + FVector(0, -97, 0), FRotator(0, Facing, 0));
        if (auto* Anim = Cast<UDreyCrewAnimInstance>(Pilot->GetAnimInstance()))
        {
            Anim->SetFittingPose(Seat.Loadout, float(Seconds));
        }
    }

    void FStage::UpdateBay(const AOrbitalGameState& State, int32 Mine, bool bCut)
    {
        auto* Lens = Camera->GetCameraComponent();
        const bool bBoard = IsBoarding(State) && State.Seats.IsValidIndex(Mine);
        const bool bReset = bBoarding && !bBoard;
        const double Time = State.GetServerWorldTimeSeconds() - State.LandAt + State.DropSeconds + State.BoardingSeconds;
        const double Close = bBoard ? FMath::SmoothStep(2.94, 3.65, Time) : 0.;
        {
            const FPod Pod(State.Seats.IsValidIndex(Mine) ? Mine : 0);
            const double Push = bBoard ? FMath::SmoothStep(.08, 2.4, Time) : 0.;
            const FVector Eye = FMath::Lerp(BayEye, Pod.Place(511, 0, 95), Push);
            Lens->SetWorldLocationAndRotation(BayOrigin + Eye, FRotator(1.-Push, (Pod.Facing.Yaw-180)*Push, 0));
        }
        for (int32 I = 0; I < AOrbitalGameState::Capacity; ++I)
        {
            const FPod Pod(I);
            if (bReset)
            {
                Crew[I]->PlayAnimation(Idle.Get(), true);
                Crew[I]->SetPlayRate(1);
                Pod.Hatch(*Hatches[I], 1.);
            }
            if (!State.Seats.IsValidIndex(I)) continue;
            const auto& Seat = State.Seats[I];
            if (bBoard)
            {
                Pod.Hatch(*Hatches[I], 1.-Close);
                if (Seat.IsOccupied() && Board.IsValid())
                {
                    if (!bBoarding)
                    {
                        Crew[I]->PlayAnimation(Board.Get(), false);
                        Crew[I]->SetPlayRate(0);
                    }
                    // Scrub the in-place sequence from the replicated clock, including late frames.
                    Crew[I]->SetPosition(FMath::Clamp(Time-.45, 0., 2.5), false);
                    Pod.BoardPilot(*Crew[I], Time-.45);
                }
            }
            else if (bCut || bReset)
            {
                Pod.BoardPilot(*Crew[I], -.45);
            }
            const int32 Signal = !Seat.IsOccupied() ? 0 : Seat.bReady ? 2 : 1;
            if (!bCut && !bReset && Signal == LastSignal[I]) continue;
            LastSignal[I] = Signal;
            Crew[I]->SetVisibility(Seat.IsOccupied());
            const FLinearColor Colour = Signal == 2 ? Ready : WorkLight;
            Beacons[I]->SetLightColor(Colour);
            Beacons[I]->SetIntensity(Signal ? 17.f : 2.f);
            Signals[I]->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(Colour)*(Signal ? 16. : 3.));
        }
        bBoarding = bBoard;
    }

    void FStage::Update(AOrbitalController& Player, const AOrbitalGameState& State, bool bLoadout)
    {
        const bool bShowCrew = bLoadout && State.Phase != EOrbitalPhase::Descent && State.Seats.IsValidIndex(Player.SeatIndex);
        const EOrbitalPhase Phase = bShowCrew || IsBoarding(State) ? EOrbitalPhase::Bay : State.Phase;
        if (!CanShow(Phase)) return;
        if (Player.GetViewTarget() != Camera.Get()) Player.SetViewTarget(Camera.Get());
        const bool bCut = Phase != LastPhase || bShowCrew != bPreview;
        if (bCut && Player.PlayerCameraManager) Player.PlayerCameraManager->SetGameCameraCutThisFrame();
        LastPhase = Phase;
        if (bPreview && !bShowCrew && FittingPilot.IsValid())
        {
            FittingPilot->SetVisibility(false, true);
            FittingPilot->SetComponentTickEnabled(false);
        }
        bPreview = bShowCrew;
        const double T = State.GetServerWorldTimeSeconds();
        auto* Lens = Camera->GetCameraComponent();
        if (Phase == EOrbitalPhase::Chart)
        {
            // The small dolly move pivots about the chart to keep the mission hit area stable.
            const FVector Eye(-560 + 3*FMath::Sin(.21*T), 7*FMath::Sin(.16*T), 180 + 2*FMath::Sin(.31*T));
            Lens->SetWorldLocationAndRotation(Eye, (FVector(0, 0, 167)-Eye).Rotation());
            Moon->SetWorldRotation(FRotator(0, 4*T, -12));
        }
        else if (bShowCrew)
        {
            UpdateFitting(State.Seats[Player.SeatIndex], Player.SeatIndex, T, bCut);
        }
        else if (Phase == EOrbitalPhase::Bay)
        {
            UpdateBay(State, Player.SeatIndex, bCut);
        }
        else
        {
            // Stagger the formation in depth. A tracking camera follows the lead pod
            // through two cloud layers while the other three peel away over the valley.
            const double U = FMath::Clamp(1 - (State.LandAt-T)/State.DropSeconds, 0., 1.);
            const double Flight = .62*U + .38*U*U;
            const FVector Start[] = {{805, -200, 54}, {1430, -67, -189}, {2260, 275, -376}, {3160, 756, -623}};
            const FVector Eye(-85+164*Flight, 28+96*Flight, -22-100*Flight);
            Lens->SetWorldLocationAndRotation(FlightOrigin + Eye*FlightScale, FRotator(0, 0, 1.7*FMath::Sin(U*UE_DOUBLE_PI)));
            for (int32 I = 0; I < AOrbitalGameState::Capacity; ++I)
            {
                const FVector Travel(202+I*79., 288+I*133., -225-I*68.);
                const FRotator Bank(0, 164+I*3.+7*Flight, 54+I*3.-11*Flight);
                Capsules[I]->SetWorldLocationAndRotation(FlightOrigin + (Start[I] + Travel*Flight)*FlightScale, Bank);
            }
        }
    }

    void FStage::Close()
    {
        if (Camera.IsValid()) Camera->Destroy();
        Camera.Reset();
        Idle.Reset();
        Board.Reset();
    }
}
