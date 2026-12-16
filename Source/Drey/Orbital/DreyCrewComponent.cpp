#include "DreyCrewComponent.h"

#include "DreyCrewAnimInstance.h"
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
#include "Misc/PackageName.h"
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

    Held = AttachProp(*Mesh);
    MedicPouch = AttachMedicPouch(*Mesh);
    if (!Held || !MedicPouch)
    {
        UE_LOG(LogTemp, Warning, TEXT("Crew gear unavailable. Check the right hand and thigh on the crew skeleton."));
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
    const FCrewSuit& Suit = Suits[SuitIndex];
    if (RenderedSlot != SuitIndex)
    {
        // A late replicated reservation can arrive after BeginPlay. Keep the same
        // component, Manny skeleton and attached equipment when changing bodies.
        const FString Path = FString::Printf(TEXT("/Game/Frontier/SK_%s.SK_%s"), Suit.Name, Suit.Name);
        USkeletalMesh* Body = LoadObject<USkeletalMesh>(nullptr, *Path);
        const bool bOriginal = !Body;
        if (bOriginal)
        {
            Body = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/RetroFuturisticSoldier/Meshes/SKM_Soldier_Manny.SKM_Soldier_Manny"));
        }
        if (Body)
        {
            Mesh->EmptyOverrideMaterials();
            Mesh->SetSkeletalMesh(Body, false);
            if (bOriginal)
            {
                Mesh->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr,
                    TEXT("/Game/RetroFuturisticSoldier/DemoAssets/Materials/MI_Soldier_10.MI_Soldier_10")));
            }
            if (auto* Node = Mesh->GetSingleNodeInstance())
            {
                Node->SetAnimationAsset(Locomotion, true);
                Node->SetPlaying(true);
            }
        }
    }
    RenderedSlot = SuitIndex;
    RenderedKit = Loadout;
    const FLinearColor Stripe = FLinearColor::FromSRGBColor(Suit.Stripe);
    if (Mesh->GetSkeletalMeshAsset()->GetFName() == TEXT("SKM_Soldier_Manny"))
    {
        auto* Material = Mesh->CreateDynamicMaterialInstance(0);
        if (Material)
        {
            Material->SetVectorParameterValue(TEXT("PrimaryColor"), Stripe);
            Material->SetVectorParameterValue(TEXT("FabricColor"), FLinearColor(.035f, .041f, .048f));
            Material->SetScalarParameterValue(TEXT("EmissionStrength"), .45f);
        }
    }
    if (Held && MedicPouch)
    {
        Tip = Equip(*Held, *MedicPouch, SuitIndex, Loadout);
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

void UDreyCrewComponent::PlayKick(float Duration)
{
    KickStarted = GetWorld()->GetTimeSeconds();
    KickDuration = Duration;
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

USkeletalMeshComponent* UDreyCrewComponent::AttachProp(USkeletalMeshComponent& Pilot)
{
    if (!Pilot.DoesSocketExist(PulseSocket)) return nullptr;
    auto* Prop = NewObject<USkeletalMeshComponent>(Pilot.GetOwner(), NAME_None, RF_Transient);
    Prop->SetupAttachment(&Pilot, PulseSocket);
    Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Prop->SetGenerateOverlapEvents(false);
    Prop->SetCanEverAffectNavigation(false);
    Prop->SetComponentTickEnabled(false);
    Prop->RegisterComponent();
    return Prop;
}

UStaticMeshComponent* UDreyCrewComponent::AttachMedicPouch(USkeletalMeshComponent& Pilot)
{
    const FName Thigh(TEXT("thigh_r"));
    if (!Pilot.DoesSocketExist(Thigh)) return nullptr;
    auto* Part = NewObject<UStaticMeshComponent>(Pilot.GetOwner());
    Part->SetupAttachment(&Pilot, Thigh);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetGenerateOverlapEvents(false);
    Part->SetCanEverAffectNavigation(false);
    Part->RegisterComponent();
    return Part;
}

FVector UDreyCrewComponent::Equip(USkeletalMeshComponent& Prop, UStaticMeshComponent& Pack, int32 Slot, EDreyLoadout Role)
{
    const auto* Art = GetDefault<UDreyCrewComponent>();
    if (!Art->Props.IsValidIndex(int32(Role)) ||
        Slot < 0 || Slot >= AOrbitalGameState::Capacity) return FVector::ZeroVector;
    const FLinearColor Stripe = FLinearColor::FromSRGBColor(Suits[Slot].Stripe);
    if (Role == EDreyLoadout::Medic)
    {
        // Measured on each fitted suit, in cm from the right hip joint. The
        // webbing sits inside the trouser surface, with the flap facing out.
        static constexpr double OuterThigh[] = {12., 6.5, 14., 12.};
        static_assert(UE_ARRAY_COUNT(OuterThigh) == AOrbitalGameState::Capacity);
        const USkeletalMeshComponent* Pilot = CastChecked<USkeletalMeshComponent>(Pack.GetAttachParent());
        const auto& Bones = Pilot->GetSkeletalMeshAsset()->GetRefSkeleton();
        const FTransform Ref = Bones.GetBoneAbsoluteTransform(Pilot->GetBoneIndex(Pack.GetAttachSocketName()));
        const FTransform Mount(FRotator(0, 156, 0), Ref.GetLocation() + FVector(-OuterThigh[Slot], 3, -14));
        Pack.SetRelativeTransform(Mount.GetRelativeTransform(Ref));
        Pack.SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Frontier/SM_MedicPouch.SM_MedicPouch")));
    }
    else
    {
        Pack.SetStaticMesh(nullptr);
    }
    Prop.EmptyOverrideMaterials();
    Prop.SetSkeletalMeshAsset(Art->Props[int32(Role)]);
    // Override only opaque finishes. Retain the original glass and display materials.
    FString Prefix = FString(DreyKit::Role(Role)).ToLower();
    Prefix[0] = FChar::ToUpper(Prefix[0]);
    for (int32 I = 0; I < Prop.GetNumMaterials(); ++I)
    {
        const auto* Original = Prop.GetMaterial(I);
        if (!Original) continue;
        const FString Key = FString::Printf(TEXT("/Game/Frontier/Kit/%s_%s"), *Prefix, *Original->GetName());
        if (FPackageName::DoesPackageExist(Key))
        {
            Prop.SetMaterial(I, LoadObject<UMaterialInterface>(nullptr, *(Key + TEXT(".") + FPackageName::GetShortName(Key))));
        }
    }
    Prop.SetVectorParameterValueOnMaterials(TEXT("DreyStripe"), FVector(Stripe));
    return FitProp(Prop, Role);
}

FVector UDreyCrewComponent::FitProp(USkeletalMeshComponent& Prop, EDreyLoadout Role, float Scale)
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
    const auto& Fit = Fits[int32(Role)];
    const FRotator Rotation(0, 180 + Fit.Yaw, 0);
    const FVector Offset = FVector(-8, 3, 0) - Rotation.RotateVector(Fit.Palm * (Scale * Fit.Size));
    Prop.SetRelativeTransform(FTransform(Rotation, Offset, FVector(Scale * Fit.Size)));
    return Fit.Tip;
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
        if (KickDuration > 0.f)
        {
            const float Progress = RollDuration > 0.f ? 1.f : float((Now - KickStarted) / KickDuration);
            CrewAnim->SetKickPose(Progress);
            if (Progress >= 1.f) KickDuration = 0.f;
        }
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
                FitProp(*Held, Loadout, 1.f - .82f * Fold);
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
