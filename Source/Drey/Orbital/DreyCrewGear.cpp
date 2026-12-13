#include "DreyCrewGear.h"

#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "MeshDescription.h"
#include "StaticMeshAttributes.h"

namespace DreyCrewGear
{
    enum EFinish { Carbon, Slate, Alloy, Paint, Light, Count };

    // Each piece is a loft through four rings. The end bevels catch the suit torch.
    // +X runs down the long axis. Wind triangles clockwise for Unreal.
    class FShell
    {
    public:
        FShell() : Attributes(Data)
        {
            Attributes.Register();
            Data.ReserveNewVertices(9000);
            Data.ReserveNewVertexInstances(9000);
            Data.ReserveNewEdges(9000);
            Data.ReserveNewTriangles(3000);
            Data.ReserveNewPolygons(3000);
            Attributes.GetVertexInstanceUVs().SetNumChannels(1);
            for (int32 I = 0; I < Count; ++I)
            {
                Groups[I] = Data.CreatePolygonGroup();
                Attributes.GetPolygonGroupMaterialSlotNames()[Groups[I]] = SlotName(I);
            }
        }

        void Plate(EFinish Finish, FVector Centre, FVector Size, FRotator Rotation = FRotator::ZeroRotator)
        {
            const double Y = Size.Y * .5, Z = Size.Z * .5;
            const double Cut = FMath::Min(Y, Z) * .42;
            const FVector2D Profile[] = {
                {Y, -Z + Cut}, {Y, Z - Cut}, {Y - Cut, Z}, {-Y + Cut, Z},
                {-Y, Z - Cut}, {-Y, -Z + Cut}, {-Y + Cut, -Z}, {Y - Cut, -Z}
            };
            Loft(Finish, Centre, Size.X, Rotation, Profile);
        }

        void Disc(EFinish Finish, FVector Centre, double Length, double Radius, FRotator Rotation = FRotator::ZeroRotator)
        {
            FVector2D Profile[16];
            for (int32 I = 0; I < 16; ++I)
            {
                const double Angle = UE_DOUBLE_PI * I / 8.0;
                Profile[I] = FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Radius;
            }
            Loft(Finish, Centre, Length, Rotation, Profile);
        }

        UStaticMesh* Bake(UObject* Outer, TArrayView<UMaterialInterface*> Finishes)
        {
            auto* Mesh = NewObject<UStaticMesh>(Outer, NAME_None, RF_Transient);
            for (int32 I = 0; I < Count; ++I)
            {
                // Runtime colour-only geometry skips the editor's texture density pass.
                auto& Material = Mesh->GetStaticMaterials().Emplace_GetRef(Finishes[I], SlotName(I));
                Material.UVChannelData = FMeshUVChannelInfo(1.f);
            }
            UStaticMesh::FBuildMeshDescriptionsParams Params;
            Params.bFastBuild = true;
            Params.bCommitMeshDescription = false;
            Params.bMarkPackageDirty = false;
            return Mesh->BuildFromMeshDescriptions({ &Data }, Params) ? Mesh : nullptr;
        }

    private:
        static FName SlotName(int32 I)
        {
            return FName(*FString::Printf(TEXT("CrewFinish%d"), I));
        }

        void Triangle(EFinish Finish, const FVector& A, const FVector& B, const FVector& C)
        {
            const FVector3f Normal(FVector::CrossProduct(C - A, B - A).GetSafeNormal());
            const FVector3f Tangent((B - A).GetSafeNormal());
            FVertexInstanceID Corners[3];
            int32 I = 0;
            for (const FVector& P : { A, B, C })
            {
                const FVertexID Vertex = Data.CreateVertex();
                Data.GetVertexPositions()[Vertex] = FVector3f(P);
                const FVertexInstanceID Corner = Data.CreateVertexInstance(Vertex);
                Attributes.GetVertexInstanceNormals()[Corner] = Normal;
                Attributes.GetVertexInstanceTangents()[Corner] = Tangent;
                Attributes.GetVertexInstanceBinormalSigns()[Corner] = 1.f;
                Corners[I++] = Corner;
            }
            Data.CreateTriangle(Groups[Finish], Corners);
        }

        void Loft(EFinish Finish, FVector Centre, double Length, FRotator Rotation, TConstArrayView<FVector2D> Profile)
        {
            const FQuat Frame = Rotation.Quaternion();
            const FVector Axis = Frame.GetAxisX() * (.5 * Length);
            const double End = FMath::Min(.16, 1.8 / Length);
            const auto Ring = [&](int32 I, int32 Level)
            {
                const bool bCap = Level == 0 || Level == 3;
                const FVector2D P = Profile[I] * (bCap ? .86 : 1.0);
                const double Along = (Level < 2 ? -1.0 : 1.0) * (bCap ? 1.0 : 1.0 - End);
                return Centre + Axis * Along + Frame.RotateVector(FVector(0, P.X, P.Y));
            };
            for (int32 I = 0; I < Profile.Num(); ++I)
            {
                const int32 J = (I + 1) % Profile.Num();
                Triangle(Finish, Centre - Axis, Ring(I, 0), Ring(J, 0));
                Triangle(Finish, Centre + Axis, Ring(J, 3), Ring(I, 3));
                for (int32 K = 0; K < 3; ++K)
                {
                    const FVector A = Ring(I, K), B = Ring(I, K + 1), C = Ring(J, K + 1), D = Ring(J, K);
                    Triangle(Finish, A, B, C);
                    Triangle(Finish, A, C, D);
                }
            }
        }

        FMeshDescription Data;
        FStaticMeshAttributes Attributes;
        FPolygonGroupID Groups[Count];
    };

    const FRotator Vertical(90, 0, 0);

    // Origin at upper spine height. Keep the central lower back clear for the archive.
    void SculptHarness(FShell& H, EDreyLoadout Kit)
    {
        const bool bHeavy = Kit == EDreyLoadout::Heavy;
        const bool bScout = Kit == EDreyLoadout::Scout;
        const double Reach = bHeavy ? 29 : bScout ? 20 : 23;
        H.Plate(Carbon, {-10, 0, 0}, {9, 35, 20});
        for (double S : {-1., 1.})
        {
            // Wrap the shoulder caps around the neck without crossing the helmet.
            H.Plate(Slate, {-3, 19 * S, 6}, {22, 13, 10}, FRotator(0, 0, 15 * S));
            H.Plate(Paint, {-2, 20 * S, 10}, {20, 8, 4}, FRotator(0, 0, 15 * S));
            H.Plate(Carbon, {-10, 17 * S, 4}, {8, 9, 14});
            H.Plate(Light, {-14, 17 * S, 5}, {1, 5, 2});
            H.Plate(Slate, {-2, Reach * S, 3}, {bHeavy ? 29. : 19., bHeavy ? 16. : 9., bHeavy ? 20. : 10.},
                FRotator(0, 0, 22 * S));
        }

        switch (Kit)
        {
        case EDreyLoadout::Lead:
            // Asymmetric command mantle, high left fin and three illuminated chevrons.
            H.Plate(Alloy, {-5, -24, 9}, {24, 16, 9}, FRotator(0, -8, -25));
            H.Plate(Paint, {-7, -26, 12}, {21, 8, 6}, FRotator(0, -8, -25));
            H.Plate(Slate, {-16, -13, 11}, {9, 8, 28}, FRotator(12, 0, 0));
            H.Plate(Light, {-19, -13, 21}, {3, 5, 2});
            H.Plate(Alloy, {-16, 0, 1}, {8, 20, 24});
            H.Plate(Carbon, {-20, 0, 2}, {3, 17, 19});
            for (double S : {-1., 1.})
            {
                for (int32 I = 0; I < 3; ++I)
                {
                    H.Plate(I == 0 ? Light : Paint, {-22, 3.5 * S, 6. - 5 * I},
                        {2, 8, 2.3}, FRotator(0, 0, 23 * S));
                }
            }
            break;
        case EDreyLoadout::Scout:
            // Low centre of mass, swept sensor blades and a single signal eye.
            H.Plate(Slate, {-13, 0, -3}, {9, 15, 24});
            H.Disc(Alloy, {-18, 0, 3}, 5, 7);
            H.Disc(Carbon, {-21, 0, 3}, 3, 5.5);
            H.Disc(Light, {-23, 0, 3}, 1.2, 3.5);
            for (double S : {-1., 1.})
            {
                H.Plate(Carbon, {-14, 13 * S, 5}, {6, 8, 30}, FRotator(-22, 0, 30 * S));
                H.Plate(Paint, {-16, 16 * S, 10}, {5, 5, 21}, FRotator(-22, 0, 30 * S));
                H.Plate(Light, {-19, 18 * S, 15}, {2, 3, 6}, FRotator(-22, 0, 30 * S));
            }
            break;
        case EDreyLoadout::Heavy:
            // Broad layered pauldrons, two tall cooling stacks and a ribbed bridge.
            H.Plate(Slate, {-15, 0, 0}, {15, 39, 31});
            for (double S : {-1., 1.})
            {
                H.Plate(Paint, {-3, 29 * S, 10}, {27, 14, 10}, FRotator(0, 0, 22 * S));
                H.Plate(Alloy, {-3, 34 * S, 1}, {22, 7, 15}, FRotator(0, 0, 16 * S));
                H.Disc(Carbon, {-18, 15 * S, 5}, 40, 7, Vertical);
                H.Disc(Alloy, {-18, 15 * S, 18}, 12, 8, Vertical);
                H.Disc(Paint, {-18, 15 * S, 8}, 8, 7.8, Vertical);
                H.Disc(Light, {-18, 15 * S, 14}, 2, 7.5, Vertical);
                for (int32 I = 0; I < 3; ++I)
                {
                    H.Plate(Light, {-17, 26 * S + S * 3 * I, 5}, {1, 1.5, 7}, FRotator(0, 0, 15 * S));
                }
            }
            for (int32 I = 0; I < 5; ++I)
            {
                H.Plate(Carbon, {-23, 0, 10. - 5 * I}, {5, 17, 3}, FRotator(17, 0, 0));
            }
            break;
        case EDreyLoadout::Medic:
            // Ceramic trauma case with a cut-in rescue mark and twin illuminated flasks.
            H.Plate(Alloy, {-15, 0, 0}, {14, 31, 32});
            H.Plate(Carbon, {-22, 0, 0}, {3, 21, 22});
            H.Plate(Light, {-24, 0, 0}, {2, 14, 4});
            H.Plate(Light, {-24.2, 0, 0}, {2, 4, 14});
            for (double S : {-1., 1.})
            {
                H.Disc(Carbon, {-14, 19 * S, -1}, 34, 5, Vertical);
                H.Disc(Alloy, {-14, 19 * S, 5}, 14, 5.5, Vertical);
                H.Disc(Paint, {-14, 19 * S, -7}, 9, 5.5, Vertical);
                H.Disc(Light, {-14, 19 * S, 13}, 2.5, 5.2, Vertical);
                H.Plate(Alloy, {-1, 25 * S, 7}, {21, 11, 8}, FRotator(0, 0, 32 * S));
            }
            break;
        }
    }

    UStaticMesh* BuildHarness(UObject* Outer, EDreyLoadout Kit, FLinearColor Stripe,
        UMaterialInterface* Surface, UMaterialInterface* Emission)
    {
        const FLinearColor Colours[Count] = {
            {.026f, .035f, .046f}, {.15f, .18f, .21f}, {.55f, .62f, .65f}, Stripe, Stripe * 3.4f
        };
        UMaterialInterface* Finishes[Count];
        for (int32 I = 0; I < Count; ++I)
        {
            auto* Material = UMaterialInstanceDynamic::Create(I == Light ? Emission : Surface, Outer);
            Material->SetVectorParameterValue(TEXT("Color"), Colours[I]);
            Finishes[I] = Material;
        }
        FShell Harness;
        SculptHarness(Harness, Kit);
        return Harness.Bake(Outer, Finishes);
    }
}
