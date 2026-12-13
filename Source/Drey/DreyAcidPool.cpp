#include "DreyAcidPool.h"

#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SceneComponent.h"
#include "DreyCharacter.h"
#include "DreyGameState.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Math/RotationMatrix.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
    constexpr float AcidRadius = 200.f;
    constexpr float AcidLifetime = 6.f;

    FTransform Patch(FVector Centre, float Yaw, FVector Radii)
    {
        return FTransform(FRotator(0, Yaw, 0), Centre, Radii / 50.);
    }

    // Stagger the swell and quick collapse of each small blister.
    FTransform Blister(int32 Index, float Age)
    {
        const float Phase = FMath::Frac(Age * (.75f + .09f * (Index % 5)) + Index * .37f);
        const float Size = .5f + (6 + Index % 7) * FMath::Min(Phase, (1 - Phase) * 5);
        const FVector At = FRotator(0, Index * 137.5f, 0).Vector() * (24 + Index * 9);
        return Patch(At + FVector(0,0,4.4), 0, FVector(Size, Size, Size * .86));
    }
}

ADreyAcidPool::ADreyAcidPool()
{
    bReplicates = true;
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = .1f;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Floor")));

    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Stain(TEXT("/Game/Effects/CreatureDeath/M_Spatter"));
    Spatter = CreateDefaultSubobject<UDecalComponent>(TEXT("Spatter"));
    Spatter->SetupAttachment(GetRootComponent());
    Spatter->SetRelativeRotation(FRotator(-90,0,0));
    Spatter->DecalSize = FVector(28, AcidRadius, AcidRadius);
    Spatter->SetDecalMaterial(Stain.Object);

    static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Surface(TEXT("/Game/Effects/CreatureDeath/M_AcidFilm.M_AcidFilm"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Glow(TEXT("/Game/Effects/CreatureDeath/M_CombatGlow.M_CombatGlow"));
    auto Layer = [this](FName LayerName, UMaterialInterface* Material)
    {
        auto* Meshes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(LayerName);
        Meshes->SetupAttachment(GetRootComponent());
        Meshes->SetStaticMesh(Sphere.Object);
        Meshes->SetMaterial(0, Material);
        Meshes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Meshes->SetGenerateOverlapEvents(false);
        Meshes->SetCanEverAffectNavigation(false);
        Meshes->SetCastShadow(false);
        Meshes->SetReceivesDecals(false);
        return Meshes;
    };
    Film = Layer(TEXT("Film"), Surface.Object);
    Depths = Layer(TEXT("Depths"), Surface.Object);
    Bubbles = Layer(TEXT("Bubbles"), Glow.Object);

    auto* Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("AcidGlow"));
    Light->SetupAttachment(GetRootComponent());
    Light->SetRelativeLocation(FVector(0,0,46));
    Light->SetCastShadows(false);
    Light->SetLightColor(FLinearColor(.10f,1.f,.012f));
    Light->SetIntensityUnits(ELightUnits::Candelas);
    Light->SetIntensity(78.f);
    Light->SetAttenuationRadius(485.f);
    Light->SetVolumetricScatteringIntensity(.22f);
}

#if WITH_EDITOR
void ADreyAcidPool::CacheEffectShaders()
{
    const auto* Pool = GetDefault<ADreyAcidPool>();
    for (auto* Material : {Pool->Film->GetMaterial(0), Pool->Bubbles->GetMaterial(0), Pool->Spatter->GetDecalMaterial()})
    {
        if (Material) Material->CacheShaders();
    }
}
#endif

void ADreyAcidPool::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode() != NM_DedicatedServer)
    {
        Film->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(.26,4.6,.014));
        Depths->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(.035,.92,.008));
        Bubbles->SetVectorParameterValueOnMaterials(TEXT("Color"), FVector(2.8,10,.09));

        // Overlapping lobes keep the edge broken but inside the 2 m hit test.
        Film->AddInstance(Patch(FVector(0,0,1), 15, FVector(150,133,2.7)));
        FRandomStream Shape(FMath::RoundToInt(GetActorLocation().X + GetActorLocation().Y));
        for (int32 I = 0; I < 12; ++I)
        {
            const float Yaw = I * 30 + Shape.FRandRange(-6,6);
            const FVector Out = FRotator(0,Yaw,0).Vector();
            const float Offset = Shape.FRandRange(88,100);
            const float Length = AcidRadius - Offset - Shape.FRandRange(0,27);
            Film->AddInstance(Patch(Out * Offset + FVector(0,0,1), Yaw,
                FVector(Length, Shape.FRandRange(49,77), Shape.FRandRange(2,3.5))));
            Depths->AddInstance(Patch(Out * Shape.FRandRange(32,126) + FVector(0,0,2.4), Yaw + 70,
                FVector(Shape.FRandRange(33,62), Shape.FRandRange(14,31), Shape.FRandRange(2,3))));
            Bubbles->AddInstance(Blister(I, 0));
            // Small flecks break the repeating scallop of the main edge.
            for (int32 J = 0; J < 3; ++J)
            {
                const float Angle = Yaw + Shape.FRandRange(-15,15);
                const float Width = Shape.FRandRange(2,8);
                const FVector At = FRotator(0,Angle,0).Vector() * Shape.FRandRange(170, AcidRadius - Width * 1.6f);
                Film->AddInstance(Patch(At + FVector(0,0,1), Angle, FVector(Width * 1.6f, Width, 1.6)));
            }
        }
        if (UMaterialInstanceDynamic* Slime = Spatter->CreateDynamicMaterialInstance())
        {
            Slime->SetVectorParameterValue(TEXT("Tint"), FLinearColor(.2f,.6f,.01f));
            Slime->SetVectorParameterValue(TEXT("Glow"), FLinearColor(.65f,5.f,.03f));
        }
    }
}

void ADreyAcidPool::Land(ADreyGameState& Game, const FHitResult& Floor, int32 SplashDamage)
{
    if (!Game.HasAuthority() || Game.Finished())
    {
        return;
    }
    const FRotator Rotation = FRotationMatrix::MakeFromZ(Floor.ImpactNormal).Rotator();
    if (auto* Pool = Game.GetWorld()->SpawnActor<ADreyAcidPool>(Floor.ImpactPoint, Rotation))
    {
        Pool->NextPulse = Game.GetServerWorldTimeSeconds() + 1.;
        Pool->SetLifeSpan(AcidLifetime);
        Game.PlayAcid(Floor.ImpactPoint + Floor.ImpactNormal * 12);
        Pool->DamageInside(SplashDamage);
        UE_LOG(LogTemp, Verbose, TEXT("Acid pool %s at %s t=%.3f"), *Pool->GetName(),
            *Pool->GetActorLocation().ToString(), Game.GetServerWorldTimeSeconds());
    }
}

void ADreyAcidPool::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    const int32 Count = Bubbles->GetInstanceCount();
    for (int32 I = 0; I < Count; ++I)
    {
        Bubbles->UpdateInstanceTransform(I, Blister(I, GetGameTimeSinceCreation()), false, I == Count - 1, true);
    }
    if (!HasAuthority())
    {
        return;
    }
    const auto* Game = GetWorld()->GetGameState<ADreyGameState>();
    if (!Game || Game->Finished())
    {
        Destroy();
        return;
    }
    const double Now = Game->GetServerWorldTimeSeconds();
    if (Now >= NextPulse && GetGameTimeSinceCreation() < AcidLifetime)
    {
        NextPulse = Now + 1.;
        DamageInside(5);
    }
}

void ADreyAcidPool::DamageInside(int32 Damage)
{
    const FVector Centre = GetActorLocation();
    const FVector Normal = GetActorUpVector();
    for (auto It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
    {
        auto* Player = It->IsValid() ? Cast<ADreyCharacter>(It->Get()->GetPawn()) : nullptr;
        if (!Player || !Player->CanBeHit())
        {
            continue;
        }
        const FVector Feet = Player->GetCharacterMovement()->GetActorFeetLocation();
        const FVector Delta = Feet - Centre;
        if (FMath::Abs(FVector::DotProduct(Delta, Normal)) <= 40 && Delta.SizeSquared() <= FMath::Square(AcidRadius) &&
            !GetWorld()->LineTraceTestByObjectType(Centre + Normal * 32, Feet + FVector(0,0,32),
                FCollisionObjectQueryParams(ECC_WorldStatic)))
        {
            Player->Hurt(Damage);
            UE_LOG(LogTemp, Verbose, TEXT("Acid pool %s hurt %s amount=%d"), *GetName(), *Player->GetName(), Damage);
        }
    }
}
