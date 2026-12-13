#include "DreyCrewComponent.h"

#include "DreyCrewAnimInstance.h"
#include "DreyCrewGear.h"
#include "OrbitalGameMode.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/BlendSpace.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/StaticMesh.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerState.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "ReferenceSkeleton.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    const FName PulseSocket(TEXT("hand_r"));

    struct FCrewSuit
    {
        const TCHAR* Name;
        FColor Stripe;
    };

    const FCrewSuit Suits[] = {
        { TEXT("Ash"),   { 255, 94, 34 } },
        { TEXT("Finch"), { 129, 218, 114 } },
        { TEXT("Rook"),  { 255, 197, 42 } },
        { TEXT("Pip"),   { 222, 242, 255 } }
    };
    static_assert(UE_ARRAY_COUNT(Suits) == AOrbitalGameState::Capacity);
    static_assert(int32(EDreyLoadout::Medic) + 1 == AOrbitalGameState::Capacity);

    UStaticMeshComponent* AttachGear(USkeletalMeshComponent* Mesh, FName Bone, const FTransform& Offset)
    {
        auto* Part = NewObject<UStaticMeshComponent>(Mesh->GetOwner());
        Part->SetupAttachment(Mesh, Bone);
        Part->SetRelativeTransform(Offset);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Part->SetCanEverAffectNavigation(false);
        Part->RegisterComponent();
        return Part;
    }

    FString CrewKey(const APlayerController& Player)
    {
        if (Player.GetLocalPlayer())
        {
            return TEXT("Host");
        }
        if (const auto* State = Player.GetPlayerState<APlayerState>())
        {
            const auto& Id = State->GetUniqueId();
            return Id.IsValid() ? TEXT("Id/") + Id.ToString() : TEXT("Name/") + State->GetPlayerName();
        }
        return {};
    }
}

void UDreyCrewManifest::Capture(UWorld& Lobby)
{
    const auto* State = Lobby.GetGameState<AOrbitalGameState>();
    Reservations.Reset();
    Reservations.SetNum(AOrbitalGameState::Capacity);
    for (auto It = Lobby.GetPlayerControllerIterator(); It; ++It)
    {
        const auto* Player = Cast<AOrbitalController>(It->Get());
        if (Player && State && State->Seats.IsValidIndex(Player->SeatIndex))
        {
            auto& Entry = Reservations[Player->SeatIndex];
            Entry.Key = CrewKey(*Player);
            Entry.Loadout = State->Seats[Player->SeatIndex].Loadout;
            UE_LOG(LogTemp, Display, TEXT("Crew reserved seat=%d suit=%s role=%s"), Player->SeatIndex,
                Suits[Player->SeatIndex].Name, DreyKit::Role(Entry.Loadout));
        }
    }
}

int32 UDreyCrewManifest::Resolve(const APlayerController& Player, EDreyLoadout& OutLoadout)
{
    // Never depend on reconnect order. Direct map starts have no reservations.
    Reservations.SetNum(AOrbitalGameState::Capacity);
    const FString Key = CrewKey(Player);
    bool Occupied[AOrbitalGameState::Capacity] = {};
    // The lobby has controllers but no pawns. During a mission use possessed crew.
    const auto* Lobby = Player.GetWorld()->GetGameState<AOrbitalGameState>();
    for (auto It = Player.GetWorld()->GetPlayerControllerIterator(); !Lobby && It; ++It)
    {
        const auto* Other = It->Get();
        if (!Other || Other == &Player || !Other->GetPawn())
        {
            continue;
        }
        const auto* Crew = Other->GetPawn()->FindComponentByClass<UDreyCrewComponent>();
        if (Crew && Reservations.IsValidIndex(Crew->GetSuitIndex()))
        {
            Occupied[Crew->GetSuitIndex()] = true;
        }
    }

    int32 FirstFree = INDEX_NONE;
    int32 Unreserved = INDEX_NONE;
    for (int32 Index = 0; Index < Reservations.Num(); ++Index)
    {
        if (Lobby ? Lobby->Seats[Index].IsOccupied() : Occupied[Index])
        {
            continue;
        }
        if (!Key.IsEmpty() && Reservations[Index].Key == Key)
        {
            OutLoadout = Reservations[Index].Loadout;
            return Index;
        }
        if (FirstFree == INDEX_NONE)
        {
            FirstFree = Index;
        }
        if (Unreserved == INDEX_NONE && Reservations[Index].Key.IsEmpty())
        {
            Unreserved = Index;
        }
    }
    const int32 Slot = Unreserved != INDEX_NONE ? Unreserved : FirstFree;
    OutLoadout = EDreyLoadout::Lead;
    if (Slot == INDEX_NONE)
    {
        return 0;
    }
    OutLoadout = EDreyLoadout(Slot);
    Reservations[Slot] = { Key, OutLoadout };
    return Slot;
}

UDreyCrewComponent::UDreyCrewComponent()
{
    SetIsReplicatedByDefault(true);
    PrimaryComponentTick.bCanEverTick = true;

    using FProp = ConstructorHelpers::FObjectFinder<USkeletalMesh>;
    static FProp Lead(TEXT("/Game/Pack/b_w_aasault_rifle/skeletal_mesh/SK_b_w_assault_rifle_animation"));
    static FProp Scout(TEXT("/Game/Pack/Sci_fi_shoot_gun/MESH/SK_Shootgun"));
    static FProp Heavy(TEXT("/Game/Pack/B_W_Mini_Gun/skeletal_mesh/b_w_Mini_gun"));
    static FProp Medic(TEXT("/Game/Pack/b_w_smg_mini/skeletal_mesh/SK_b_w_smg_mini"));
    Props = { Lead.Object, Scout.Object, Heavy.Object, Medic.Object };
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Emissive(TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Surface(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    GearMaterial = Surface.Object;
    GlowMaterial = Emissive.Object;
}

void UDreyCrewComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);
    DOREPLIFETIME(UDreyCrewComponent, SuitIndex);
    DOREPLIFETIME(UDreyCrewComponent, Loadout);
}

void UDreyCrewComponent::BeginPlay()
{
    Super::BeginPlay();
    auto* Character = CastChecked<ACharacter>(GetOwner());
    if (Character->HasAuthority())
    {
        // SpawnDefaultPawn can start play before the controller possesses the character.
        Character->ReceiveControllerChangedDelegate.AddDynamic(this, &UDreyCrewComponent::OnControllerChanged);
        OnControllerChanged(Character, nullptr, Character->GetController());
    }
    if (GetNetMode() == NM_DedicatedServer)
    {
        SetComponentTickEnabled(false);
        return;
    }

    Mesh = Character->GetMesh();
    auto* Body = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Meshes/SKM_Soldier_Manny.SKM_Soldier_Manny"));
    Locomotion = LoadObject<UBlendSpace>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Anims/Unarmed/BS_Idle_Walk_Run.BS_Idle_Walk_Run"));
    Jump = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Anims/Unarmed/Jump/MM_Jump.MM_Jump"));
    Fall = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Anims/Unarmed/Jump/MM_Fall_Loop.MM_Fall_Loop"));
    Land = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Anims/Unarmed/Jump/MM_Land.MM_Land"));
    if (!Body || !Locomotion || !Mesh)
    {
        UE_LOG(LogTemp, Error, TEXT("Crew mesh or locomotion missing. Check /Game/RetroFuturisticSoldier in the cook."));
        SetComponentTickEnabled(false);
        return;
    }

    Mesh->SetSkeletalMeshAsset(Body);
    Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Mesh->SetGenerateOverlapEvents(false);
    const FVector Offset(0, 0, -Character->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight());
    const FRotator Facing(0, -90, 0);
    Mesh->SetRelativeLocationAndRotation(Offset, Facing);
    Character->CacheInitialMeshOffset(Offset, Facing);

    // This preset enables the textile mask in addition to the armour tint.
    if (auto* Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/RetroFuturisticSoldier/DemoAssets/Materials/MI_Soldier_10.MI_Soldier_10")))
    {
        Mesh->SetMaterial(0, Material);
    }
    Mesh->SetAnimInstanceClass(UDreyCrewAnimInstance::StaticClass());
    if (auto* Node = Mesh->GetSingleNodeInstance())
    {
        Node->SetAnimationAsset(Locomotion, true);
        Node->SetPlaying(true);
    }
    else
    {
        UE_LOG(LogTemp, Warning, TEXT("Crew pulse layer unavailable. Using base locomotion."));
        Mesh->PlayAnimation(Locomotion, true);
    }

    const FName Spine(TEXT("spine_05"));
    const int32 SpineIndex = Mesh->GetBoneIndex(Spine);
    if (GearMaterial && GlowMaterial && Mesh->DoesSocketExist(PulseSocket) && SpineIndex != INDEX_NONE)
    {
        // The right knuckles run along hand-local -X. Harness geometry is authored
        // in the upper spine's reference frame with X pointing forward.
        Held = NewObject<USkeletalMeshComponent>(Character);
        Held->SetupAttachment(Mesh, PulseSocket);
        Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Held->SetGenerateOverlapEvents(false);
        Held->SetCanEverAffectNavigation(false);
        Held->SetComponentTickEnabled(false);
        Held->RegisterComponent();
        const FTransform Ref = Body->GetRefSkeleton().GetBoneAbsoluteTransform(SpineIndex);
        const FTransform Mount(FRotator(0, 90, 0), Ref.GetLocation());
        Harness = AttachGear(Mesh, Spine, Mount.GetRelativeTransform(Ref));
    }
    else
    {
        UE_LOG(LogTemp, Warning, TEXT("Crew gear unavailable. Check Manny hand, spine and Engine materials."));
    }
    ApplySuit();
    AddTickPrerequisiteComponent(Character->GetCharacterMovement());
    Mesh->AddTickPrerequisiteComponent(this);
}

void UDreyCrewComponent::OnControllerChanged(APawn* Pawn, AController* OldController, AController* NewController)
{
    const auto* Player = Cast<APlayerController>(NewController);
    if (!Player || !Pawn->HasAuthority())
    {
        return;
    }

    auto* Manifest = GetWorld()->GetGameInstance()->GetSubsystem<UDreyCrewManifest>();
    SuitIndex = Manifest->Resolve(*Player, Loadout);
    ApplySuit();
    Pawn->ForceNetUpdate();
}

void UDreyCrewComponent::ApplySuit()
{
    if (!Mesh || !Mesh->GetSkeletalMeshAsset() || SuitIndex < 0 || SuitIndex >= AOrbitalGameState::Capacity)
    {
        return;
    }
    // Both replicated fields can notify in the same frame.
    if (RenderedSlot == SuitIndex && RenderedKit == Loadout)
    {
        return;
    }
    RenderedSlot = SuitIndex;
    RenderedKit = Loadout;
    const FCrewSuit& Suit = Suits[SuitIndex];
    const FLinearColor Stripe = FLinearColor::FromSRGBColor(Suit.Stripe);
    const float Width = Loadout == EDreyLoadout::Heavy ? 1.12f : Loadout == EDreyLoadout::Scout ? .94f : 1.f;
    Mesh->SetRelativeScale3D(FVector(Width, 1, 1));
    if (auto* Material = Mesh->CreateDynamicMaterialInstance(0))
    {
        Material->SetVectorParameterValue(TEXT("PrimaryColor"), FLinearColor(.44f, .48f, .52f));
        Material->SetVectorParameterValue(TEXT("FabricColor"), FLinearColor(.035f, .041f, .048f));
        Material->SetScalarParameterValue(TEXT("EmissionStrength"), .45f);
    }
    if (Held && Harness && Props.IsValidIndex(int32(Loadout)))
    {
        Harness->SetStaticMesh(DreyCrewGear::BuildHarness(this, Loadout, Stripe, GearMaterial, GlowMaterial));
        Held->EmptyOverrideMaterials();
        Held->SetSkeletalMeshAsset(Props[int32(Loadout)]);
        Held->SetVectorParameterValueOnMaterials(TEXT("DreyStripe"), FVector(Stripe));
        FitProp();
    }
    UE_LOG(LogTemp, Display, TEXT("Crew applied actor=%s seat=%d suit=%s mesh=%s role=%s"), *GetOwner()->GetName(),
        SuitIndex, Suit.Name, *Mesh->GetSkeletalMeshAsset()->GetName(), DreyKit::Role(Loadout));
}

void UDreyCrewComponent::PlayRoll(FVector WorldDirection, float Duration)
{
    if (!Mesh || !FMath::IsFinite(Duration) || Duration <= 0.f || WorldDirection.ContainsNaN())
    {
        return;
    }
    const FVector Direction = WorldDirection.GetSafeNormal2D();
    if (!Direction.IsNearlyZero())
    {
        bReloading = false;
        RollDirection = Direction;
        RollStarted = GetWorld()->GetTimeSeconds();
        RollDuration = Duration;
    }
}

void UDreyCrewComponent::SetFocused(bool bFocused)
{
    bFocusHeld = bFocused;
}

void UDreyCrewComponent::SetReloadProgress(float Progress)
{
    // Keep the last pose during an interruption so the hands blend out from where they were.
    bReloading = Progress >= 0.f && RollDuration <= 0.f;
    if (bReloading)
    {
        ReloadProgress = FMath::Min(Progress, 1.f);
    }
}

void UDreyCrewComponent::PlayPulse()
{
    PulseStarted = GetWorld()->GetTimeSeconds();
    PoseWeight = FMath::Max(PoseWeight, .7f);
}

void UDreyCrewComponent::PlayFlash(UNiagaraSystem* System, float Scale) const
{
    if (!System || !Held || !Held->GetSkeletalMeshAsset()) return;
    // Follow the raised hand through the first frame of a pulse, including remote poses.
    const FVector At = Held->GetRelativeTransform().TransformPosition(Tip);
    UNiagaraFunctionLibrary::SpawnSystemAttached(System, Mesh, PulseSocket, At,
        FRotator(0, 180, 0), FVector(Scale), EAttachLocation::KeepRelativeOffset, true, ENCPoolMethod::AutoRelease);
    UE_LOG(LogTemp, Verbose, TEXT("Drey FX %s on %s"), *System->GetName(), *GetOwner()->GetName());
}

void UDreyCrewComponent::FitProp(float Scale)
{
    // Reference pose coordinates in each vendor mesh. Keep the palm fixed during a roll.
    struct FFit { FVector Palm, Tip; float Yaw, Size; };
    static const FFit Fits[] = {
        {{0,-17,3}, {0,34.2,18.9}, -90, .91f},
        {{0,-6,-10}, {0,86.6,4.6}, -90, .72f},
        {{-13,0,-5}, {65.3,0,-1.7}, 0, .96f},
        {{0,-10,-1}, {0,30.3,8.5}, -90, 1.f}
    };
    static_assert(UE_ARRAY_COUNT(Fits) == int32(EDreyLoadout::Medic) + 1);
    const auto& Fit = Fits[int32(Loadout)];
    Tip = Fit.Tip;
    const FRotator Rotation(0, 180 + Fit.Yaw, 0);
    const FVector Offset = FVector(-8, 3, 0) - Rotation.RotateVector(Fit.Palm * (Scale * Fit.Size));
    Held->SetRelativeTransform(FTransform(Rotation, Offset, FVector(Scale * Fit.Size)));
}

FVector UDreyCrewComponent::GetPulseOrigin() const
{
    if (Held && Held->GetSkeletalMeshAsset())
    {
        return Held->GetComponentTransform().TransformPosition(Tip);
    }
    if (Mesh && Mesh->DoesSocketExist(PulseSocket))
    {
        return Mesh->GetSocketLocation(PulseSocket);
    }
    const AActor* OwnerActor = GetOwner();
    return OwnerActor->GetActorLocation() + OwnerActor->GetActorRightVector() * 34;
}

void UDreyCrewComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    const auto* Character = CastChecked<ACharacter>(GetOwner());
    auto* Node = Mesh->GetSingleNodeInstance();
    if (!Node)
    {
        return;
    }

    const double Now = GetWorld()->GetTimeSeconds();
    const float Age = float(Now - PulseStarted);
    const bool bRaised = bFocusHeld || Age < (Loadout == EDreyLoadout::Scout ? .9f : .38f);
    PoseWeight = FMath::FInterpConstantTo(PoseWeight, bRaised ? 1.f : 0.f, DeltaTime, bRaised ? 9.f : 4.f);
    if (auto* CrewAnim = Cast<UDreyCrewAnimInstance>(Node))
    {
        const float Pitch = FMath::Clamp(float(Character->GetBaseAimRotation().GetNormalized().Pitch), -55.f, 65.f);
        const float Kick = FMath::SmoothStep(0.f, .045f, Age) * (1.f - FMath::SmoothStep(.045f, .18f, Age));
        // Keep focus and kick live underneath. Scout stays braced between consecutive cycles.
        ReloadWeight = FMath::FInterpConstantTo(ReloadWeight, bReloading ? 1.f : 0.f, DeltaTime,
            RollDuration > 0.f ? 14.f : 8.f);
        const float Recovery = Loadout == EDreyLoadout::Scout ? 1.f : 1.f - FMath::SmoothStep(.84f, 1.f, ReloadProgress);
        CrewAnim->SetCombatPose(Loadout, FMath::SmoothStep(0.f, 1.f, PoseWeight), Pitch, Kick,
            ReloadProgress, FMath::SmoothStep(0.f, 1.f, ReloadWeight) * Recovery);
        if (RollDuration > 0.f)
        {
            // Reproject each frame so turning the view cannot steer an accepted roll.
            const FVector Direction = Mesh->GetComponentQuat().UnrotateVector(RollDirection).GetSafeNormal2D();
            const float Progress = float((Now - RollStarted) / RollDuration);
            CrewAnim->SetRollPose(Direction, Progress);
            if (Held)
            {
                // Retract the prop into the glove during the tight part of the roll.
                const float Fold = FMath::SmoothStep(0.f, .2f, FMath::Min(Progress, 1.f - Progress));
                FitProp(1.f - .82f * Fold);
            }
            if (Progress >= 1.f)
            {
                RollDuration = 0.f;
            }
        }
    }

    const FVector Velocity = Character->GetVelocity();
    const bool bFalling = Character->GetCharacterMovement()->IsFalling();
    UAnimationAsset* Next = Locomotion;
    if (bFalling && Fall)
    {
        Next = Velocity.Z > 0 && Jump ? Jump.Get() : Fall.Get();
    }
    else if (Land && Velocity.SizeSquared2D() < 100.f &&
        (bWasFalling || (Node->GetAnimationAsset() == Land && Node->IsPlaying())))
    {
        Next = Land;
    }
    bWasFalling = bFalling;
    if (Next != Node->GetAnimationAsset())
    {
        Node->SetAnimationAsset(Next, Next == Locomotion || Next == Fall);
        Node->SetPlaying(true);
    }
    if (Next == Locomotion)
    {
        const FVector Local = Character->GetActorRotation().UnrotateVector(Velocity);
        const double Direction = FMath::RadiansToDegrees(FMath::Atan2(Local.Y, Local.X));
        // The last run samples are at 600 cm/s. Scale cadence only beyond that gait.
        const float RunSpeed = FMath::Max(1.f, Locomotion->GetBlendParameter(1).Max);
        const float Speed = FMath::Min(float(Local.Size2D()), 800.f);
        Node->SetBlendSpacePosition(FVector(Direction, FMath::Min(Speed, RunSpeed), 0));
        Node->SetPlayRate(FMath::Max(1.f, Speed / RunSpeed));
    }
}
