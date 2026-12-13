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
                Mesh->GetStaticMaterials().Emplace(Finishes[I], SlotName(I));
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

    const FRotator Across(0, 90, 0);
    const FRotator Vertical(90, 0, 0);

    // One shared gauntlet saddle. Silhouettes above it are unique to each kit.
    FVector SculptHeld(FShell& G, EDreyLoadout Kit)
    {
        G.Plate(Carbon, {0, 0, 0}, {7, 5, 19}, FRotator(12, 0, 0));
        G.Plate(Alloy, {0, 0, -8}, {9, 7, 3});
        G.Plate(Carbon, {7, 0, 9}, {39, 10, 11});
        G.Plate(Slate, {12, -5, 3}, {16, 7, 7});
        for (double S : {-1., 1.})
        {
            G.Disc(Paint, {2, 5.2 * S, 9}, 1.8, 4.1, Across);
            G.Disc(Carbon, {2, 6.3 * S, 9}, 1, 2.5, Across);
            G.Disc(Light, {2, 6.9 * S, 9}, .4, 1.4, Across);
        }

        switch (Kit)
        {
        case EDreyLoadout::Lead:
            // A long swept spine with a broken, illuminated dorsal crest.
            G.Plate(Slate, {-11, 0, 10}, {22, 11, 13}, FRotator(-9, 0, 0));
            G.Plate(Alloy, {15, 0, 14}, {37, 13, 8});
            G.Plate(Carbon, {35, 0, 10}, {45, 10, 10});
            G.Plate(Light, {38, 0, 11}, {33, 10.6, 1.6});
            for (double S : {-1., 1.})
            {
                G.Plate(Paint, {19, 6.4 * S, 11}, {23, 2, 9}, FRotator(-8, 0, 0));
                G.Plate(Slate, {43, 5.2 * S, 14}, {25, 3, 4}, FRotator(-6, 0, 0));
                for (int32 I = 0; I < 3; ++I)
                {
                    G.Plate(Carbon, {15. + 4 * I, 7.6 * S, 11}, {2, 1, 6}, FRotator(24, 0, 0));
                }
            }
            G.Plate(Carbon, {7, 0, 19}, {17, 6, 4}, FRotator(8, 0, 0));
            G.Plate(Light, {9, 0, 21}, {8, 3, 1});
            G.Disc(Alloy, {57, 0, 10}, 7, 6);
            G.Disc(Carbon, {61, 0, 10}, 2, 4.9);
            G.Disc(Light, {62, 0, 10}, 1, 2.8);
            return {62.5, 0, 10};
        case EDreyLoadout::Scout:
            // Low, flared twin lobes around a bright central seam.
            G.Plate(Slate, {-6, 0, 10}, {25, 13, 14}, FRotator(-10, 0, 0));
            G.Plate(Paint, {12, 0, 14}, {22, 18, 8});
            G.Plate(Carbon, {29, 0, 10}, {27, 16, 12});
            for (double S : {-1., 1.})
            {
                G.Disc(Slate, {32, 5.7 * S, 10}, 23, 6.4);
                G.Disc(Alloy, {41, 5.7 * S, 10}, 5, 7);
                G.Disc(Carbon, {44, 5.7 * S, 10}, 2, 5.5);
                G.Disc(Light, {45, 5.7 * S, 10}, .7, 3.5);
                G.Plate(Paint, {29, 10.6 * S, 10}, {13, 4, 7});
                G.Plate(Alloy, {9, 8.5 * S, 10}, {4, 2, 10}, FRotator(-24, 0, 0));
            }
            G.Plate(Light, {31, 0, 15}, {23, 2, 2});
            return {45.5, 0, 10};
        case EDreyLoadout::Heavy:
            // A massive suspended turbine and staggered armour hoops.
            G.Plate(Slate, {-4, 0, 11}, {32, 18, 19});
            G.Plate(Paint, {-4, 0, 20}, {23, 15, 5});
            G.Disc(Carbon, {23, 0, 11}, 28, 12);
            G.Disc(Alloy, {31, 0, 11}, 6, 13);
            G.Disc(Slate, {45, 0, 11}, 45, 7);
            for (int32 I = 0; I < 6; ++I)
            {
                const double A = I * UE_DOUBLE_PI / 3.;
                G.Disc(Carbon, {51, 7 * FMath::Cos(A), 11 + 7 * FMath::Sin(A)}, 34, 2.6);
                G.Disc(Light, {68, 7 * FMath::Cos(A), 11 + 7 * FMath::Sin(A)}, .6, 1.5);
            }
            G.Disc(Paint, {41, 0, 11}, 5, 10.6);
            G.Disc(Alloy, {61, 0, 11}, 7, 10.5);
            G.Disc(Light, {68, 0, 11}, 1, 4);
            for (double S : {-1., 1.})
            {
                G.Plate(Slate, {20, 11 * S, 11}, {25, 6, 15});
                for (int32 I = 0; I < 4; ++I)
                {
                    G.Plate(Paint, {13. + 4 * I, 14 * S, 10}, {2, 1.5, 9}, FRotator(18, 0, 0));
                }
            }
            return {68.5, 0, 11};
        case EDreyLoadout::Medic:
            // Split porcelain fins around a luminous floating core.
            G.Plate(Alloy, {-4, 0, 12}, {20, 12, 12}, FRotator(-8, 0, 0));
            G.Disc(Carbon, {16, 0, 10}, 16, 8);
            G.Disc(Paint, {21, 0, 10}, 7, 9);
            G.Disc(Light, {33, 0, 10}, 19, 3);
            for (double S : {-1., 1.})
            {
                G.Plate(Alloy, {31, 0, 10 + 6 * S}, {31, 9, 5}, FRotator(-5 * S, 0, 0));
                G.Plate(Slate, {39, 0, 10 + 5 * S}, {10, 10, 5});
                G.Plate(Paint, {12, 8 * S, 11}, {10, 2, 8});
            }
            G.Disc(Slate, {46, 0, 10}, 4, 6);
            G.Disc(Light, {48, 0, 10}, .8, 3.8);
            return {48.4, 0, 10};
        }
        return FVector::ZeroVector;
    }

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

    FModel Build(UObject* Outer, EDreyLoadout Kit, FLinearColor Stripe,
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
        FShell Held, Harness;
        const FVector Tip = SculptHeld(Held, Kit);
        SculptHarness(Harness, Kit);
        return { Held.Bake(Outer, Finishes), Harness.Bake(Outer, Finishes), Tip };
    }
}
