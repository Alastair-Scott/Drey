#include "BlackpineFacilities.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"

// Client render layers. The shared collision setup lives in CreateSpillway.
namespace Blackpine
{
    UStaticMesh* LoadProp(const TCHAR* Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Frontier/SM_%s.SM_%s"), Name, Name);
        auto* Mesh = LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
        if (!Mesh || Mesh->GetBoundingBox().GetSize().GetMin() <= UE_SMALL_NUMBER)
        {
            UE_LOG(LogTemp, Warning, TEXT("Blackpine missing usable prop %s"), Name);
            return nullptr;
        }
        return Mesh;
    }

    UStaticMesh* LoadLayer(const TCHAR* Name)
    {
        const FString Path = FString::Printf(TEXT("/Game/Frontier/Blackpine/SM_%s.SM_%s"), Name, Name);
        return LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
    }

    UStaticMeshComponent* PlaceMesh(AActor& Owner, UStaticMesh* Mesh, const FVector& Base,
        double Yaw, double Scale, USceneComponent* Parent)
    {
        auto* Piece = NewObject<UStaticMeshComponent>(&Owner, NAME_None, RF_Transient);
        Piece->SetMobility(Parent ? EComponentMobility::Movable : EComponentMobility::Static);
        Piece->SetCanEverAffectNavigation(false);
        Piece->SetGenerateOverlapEvents(false);
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetStaticMesh(Mesh);
        if (Parent) Piece->SetupAttachment(Parent);
        Piece->SetRelativeLocationAndRotation(Base, FRotator(0, Yaw, 0));
        Piece->SetRelativeScale3D(FVector(Scale));
        Piece->RegisterComponent();
        return Piece;
    }

    void DressFacilities(AActor& Owner, TWeakObjectPtr<UStaticMeshComponent> (&RelayHandles)[2])
    {
        TMap<FName, UStaticMeshComponent*> Surfaces;
        TArray<UStaticMeshComponent*> Logs;
        for (TActorIterator<AStaticMeshActor> It(Owner.GetWorld()); It; ++It)
        {
            auto* Piece = It->GetStaticMeshComponent();
            UStaticMesh* Mesh = Piece->GetStaticMesh();
            if (!Mesh || !Piece->IsVisible()) continue;
            const FName Name = Mesh->GetFName();
            // Old end caps overlap the procedural stacks and the two saw houses.
            if (Name == TEXT("SM_QX_LogWall_01"))
            {
                Logs.Add(Piece);
            }
            if (Name == TEXT("SM_DropZone") || Name == TEXT("SM_Headworks") ||
                Name == TEXT("SM_ArchiveStation") || Name == TEXT("SM_FreightDeck") ||
                Name == TEXT("SM_FacilityLights"))
            {
                Surfaces.Add(Name, Piece);
            }
        }

        auto Replace = [&](FName Original, const TCHAR* Name)
        {
            auto* Previous = Surfaces.FindRef(Original);
            auto* Surface = LoadLayer(Name);
            if (!Previous || !Surface)
            {
                UE_LOG(LogTemp, Warning, TEXT("Blackpine keeping existing %s"), *Original.ToString());
                return false;
            }
            auto* Piece = PlaceMesh(Owner, Surface, FVector::ZeroVector, 0, 1);
            Piece->SetCastShadow(Previous->CastShadow);
            Previous->SetVisibility(false);
            return true;
        };

        // Local +X is the face, the origin is on the floor. Fit inside the collision-backed
        // dimensions before rotating. Uniform scaling keeps the machinery in proportion.
        auto Fit = [&](UStaticMesh* Mesh, FVector Base, double Yaw, FVector Envelope)
        {
            const double Scale = (Envelope / Mesh->GetBoundingBox().GetSize()).GetMin();
            auto* Piece = PlaceMesh(Owner, Mesh, Base, Yaw, Scale);
            Piece->SetCullDistance(15000);
            return Piece;
        };
        if (!Replace(TEXT("SM_FacilityLights"), TEXT("FacilitySignals"))) return;

        int32 Areas = 0;
        auto* Pod = LoadProp(TEXT("DropPod"));
        auto* Cache = LoadProp(TEXT("Cache"));
        if (Pod && Cache && Replace(TEXT("SM_DropZone"), TEXT("PodHollow")))
        {
            for (int Y : {-750,-250,250,750}) Fit(Pod, FVector(-600,Y,44), 0, {374,374,462});
            for (const FVector& Case : {FVector(16300,-13500,2018), FVector(16600,-13500,2018), FVector(16400,-13340,2018)})
                Fit(Cache, Case, 90, {140,206,108});
            ++Areas;
        }

        auto* Lever = LoadLayer(TEXT("RelayLever"));
        auto* Relay = Lever ? LoadLayer(TEXT("RelayBody")) : nullptr;
        if (!Relay)
        {
            Lever = nullptr;
            Relay = LoadProp(TEXT("Relay"));
        }
        auto* Logger = LoadProp(TEXT("Logger"));
        auto* Saw = LoadLayer(TEXT("SawLine"));
        if (!Saw) Saw = LoadProp(TEXT("Sawmill"));
        if (Relay && Logger && Saw && Replace(TEXT("SM_Headworks"), TEXT("SpillwayMill")))
        {
            for (auto* Log : Logs) Log->SetVisibility(false);
            // Bring the working faces forward of the original cabinet plaques.
            const FVector Cabinet[] = {{24858,-5100,624}, {29058,-2400,624}};
            for (int Index = 0; Index < 2; ++Index)
            {
                auto* Body = Fit(Relay, Cabinet[Index], 180, {134,164,196});
                if (Lever)
                {
                    // The spindle in mill.py, reflected on Y for FBX and expressed in local cm.
                    RelayHandles[Index] = PlaceMesh(Owner, Lever, {25.8,2.3,50.9}, 0, 1, Body);
                }
            }
            for (int X : {25760,26160})
                Fit(Saw, FVector(X,-5290,600), 90, {392,375,370});
            Fit(Logger, {35000,-3650,598}, 174, {800,420,420});
            if (auto* Winch = LoadProp(TEXT("Winch")))
            {
                for (int Side : {-1,1})
                {
                    Fit(Winch, FVector(29630,-2800+508*Side,724), -90*Side, {130,166,155});
                    Fit(Winch, FVector(33370,-2800+508*Side,724), -90*Side, {130,166,155});
                }
            }
            if (auto* Generator = LoadProp(TEXT("Generator")))
            {
                Fit(Generator, {26300,-4200,740}, 90, {130,182,132});
                Fit(Generator, {28800,-4500,740}, 90, {130,182,132});
                Fit(Generator, {35200,-2300,726}, -90, {130,182,132});
            }
            ++Areas;
        }

        auto* Tank = LoadProp(TEXT("Tank"));
        auto* Freezer = LoadProp(TEXT("Freezer"));
        auto* Dock = LoadProp(TEXT("CoreCradle"));
        auto* Trim = LoadLayer(TEXT("StationTrim"));
        if (Trim && Tank && Freezer && Dock && Replace(TEXT("SM_ArchiveStation"), TEXT("Station09")))
        {
            PlaceMesh(Owner, Trim, FVector::ZeroVector, 0, 1);
            auto* Decon = LoadProp(TEXT("Decon"));
            for (int Side : {-1,1})
            {
                if (Decon) Fit(Decon, FVector(52094,-16200+427*Side,3607), 0, {187,185,292});
                for (int X : {52700,53300,53900,54500})
                    Fit(Tank, FVector(X,-16200+700*Side,3655), -90*Side, {300,300,388});
                for (int X : {52900,54500})
                {
                    for (int Door : {-1,1})
                        Fit(Freezer, FVector(X+74*Door,-16200+400*Side,3631), -90*Side, {136,145,219});
                }
            }
            Fit(Dock, {53900,-16400,3728}, 180, {114,105,48});
            ++Areas;
        }

        if (auto* Mast = LoadProp(TEXT("Mast")); Mast && Replace(TEXT("SM_FreightDeck"), TEXT("FreightPad")))
        {
            Fit(Mast, {63200,6500,765}, 180, {229,229,420});
            ++Areas;
        }
        UE_LOG(LogTemp, Display, TEXT("Blackpine Frontier facilities %d/4, retired log sections %d"), Areas, Logs.Num());
    }
}
