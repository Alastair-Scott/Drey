#include "BlackpineEncounters.h"
#include "../DreyCharacter.h"
#include "../DreyGameState.h"
#include "../DreyNibbler.h"
#include "../DreyHeavy.h"
#include "Engine/World.h"
#include "NavigationSystem.h"
#include "GameFramework/PlayerController.h"

namespace
{
    struct FForagePair
    {
        FVector Start;
        FVector Cover;
    };
    const FForagePair Hollow[] = {
        {{900,-700,0}, {1000,-1200,0}}, {{1000,-200,0}, {1200,-900,0}},
        {{900,300,0}, {1100,1000,0}}, {{1000,800,0}, {800,1300,0}}
    };

    struct FTrailTurn
    {
        const TCHAR* Name;
        FVector Gate;
        FVector Feet;
        FVector Forward;
    };
    // The gate is 78 m along each trail. A walking player covers 24 m before launch.
    const FTrailTurn Trails[] = {
        {TEXT("Ridge"), {3768,-6434,781}, {6329,-7536,1081}, FVector(58,-29,0).GetSafeNormal()},
        {TEXT("Creek"), {7075,3198,-433}, {9446,4688,-583}, FVector(49,27,0).GetSafeNormal()}
    };

    struct FPackSite
    {
        FVector Centre;
        FVector Forward;
        int32 Min, Max;
    };
    const FPackSite Packs[2][3] = {
        {{{8700,-8900,1375}, {2,-1,0}, 3,5}, {{13400,-12600,1940}, {5,-1,0}, 5,8},
         {{19200,-12940,2000}, {1,0,0}, 4,7}},
        {{{11400,4920,-600}, {7,1,0}, 3,5}, {{15800,4810,-560}, {6,-1,0}, 5,8},
         {{20400,3890,-440}, {3,-1,0}, 4,7}}
    };

    // Centreline bends from valley.py, in ascending X. Stop at the mill approaches.
    const FVector RidgeBends[] = {
        {8900,-9000,1400}, {11700,-12300,1900}, {16200,-13100,2000}, {20000,-12900,2000},
        {22200,-11200,1700}, {22800,-8800,1200}, {24400,-7000,600}
    };
    const FVector CreekBends[] = {
        {13400,5200,-600}, {19600,4200,-500}, {22200,3200,-300}, {24800,-300,500}, {25400,-1100,600}
    };
    const TConstArrayView<FVector> PackLanes[] = {RidgeBends, CreekBends};

    FVector PackSample(int32 Route, FVector Start, double Ahead, double Across)
    {
        for (const FVector& Bend : PackLanes[Route])
        {
            if (Bend.X <= Start.X) continue;
            const double Length = FVector::Dist2D(Start, Bend);
            if (Ahead <= Length)
            {
                const FVector Tangent = (Bend - Start) / Length;
                return Start + Tangent * Ahead + FVector(-Tangent.Y, Tangent.X, 0) * Across;
            }
            Ahead -= Length;
            Start = Bend;
        }
        return Start;
    }

    const FBox Yard(FVector(24400,-5600,300), FVector(29400,-2000,1000));
    const FVector Reinforcements[] = {
        {25600,-5550,600}, {28400,-2100,600}, {28200,-5200,600},
        {27400,-2300,600}, {26600,-5200,600}, {28900,-4800,600}, {25900,-4000,600}
    };

    // Pincer from the two incoming trails even if the squad covers the yard.
    const FVector Approaches[] = {{24400,-7000,600}, {25400,-1100,600}};

    // Authored feet in cm. The south lane stays clear for the Matriarch.
    const FVector Climb[] = {{39354,-8517,1529}, {39676,-8297,1529}, {40694,-9622,1810}};
    const FVector Lab[] = {{53400,-16200,3607}, {53700,-15800,3607}, {54200,-16600,3607}};
    const FVector Service[] = {{57746,-9993,2869}, {58133,-10044,2869}, {58407,-7991,2527}};
    const FVector West[] = {{58700,6100,700}, {59000,7600,700}, {59900,9000,700}};
    const FVector East[] = {{65200,5900,700}, {65100,7600,700}, {64400,4100,700}};
    const FVector North[] = {{60900,3300,700}, {62000,3100,700}, {63400,3500,700}};
    const FVector SouthGap(62000,9900,700);

    // Rear entries sit on the already swept route. They only open once the crew moves clear.
    const FVector ClimbRear[] = {{36000,-3000,600}, {36700,-3500,700}};
    const FVector LabRear[] = {{49000,-13800,3300}, {50000,-14800,3600}};

    enum EWaveIndex : int32 { MillWave, FirstBridge, SecondBridge, LastBridge, ClimbWave, LabWave, EscapeWave, FirstHold, SecondHold, BreachWave, LastWave };

    struct FSpecial
    {
        EDreyHeavyKind Kind;
        int32 MinCrew;
        int32 Second;
        FVector Feet;
    };
    using EKind = EDreyHeavyKind;
    const FSpecial FirstBridgePack[] = {{EKind::Springheel, 1, 0, Reinforcements[0]}};
    const FSpecial SecondBridgePack[] = {{EKind::Springheel, 2, 4, Approaches[1]}};
    const FSpecial LastBridgePack[] = {{EKind::Springheel, 1, 0, Approaches[0]}, {EKind::Springheel, 4, 7, Reinforcements[2]}};
    const FSpecial ClimbPack[] = {{EKind::Gallnut, 1, 0, Climb[0]}};
    const FSpecial LabPack[] = {{EKind::Bulwark, 1, 0, Lab[0]}, {EKind::Springheel, 3, 7, LabRear[0]}};
    const FSpecial EscapePack[] = {{EKind::Springheel, 1, 0, Service[0]}, {EKind::Gallnut, 2, 7, Lab[0]}};
    const FSpecial FirstPack[] = {
        {EKind::Gallnut, 1, 0, West[0]}, {EKind::Springheel, 2, 7, East[0]}, {EKind::Bulwark, 4, 14, West[1]}
    };
    const FSpecial SecondPack[] = {
        {EKind::Springheel, 1, 0, East[0]}, {EKind::Gallnut, 2, 7, North[0]}, {EKind::Springheel, 4, 14, East[1]}
    };
    const FSpecial BreachPack[] = {
        {EKind::Matriarch, 1, 0, SouthGap}, {EKind::Springheel, 3, 7, North[0]}, {EKind::Gallnut, 4, 14, West[0]}
    };
    const FSpecial LastPack[] = {{EKind::Springheel, 2, 0, East[0]}, {EKind::Gallnut, 3, 7, West[0]}};

    struct FWave
    {
        const TCHAR* Name;
        TConstArrayView<FVector> Primary;
        TConstArrayView<FVector> Flank;
        TConstArrayView<FSpecial> Specials;
        int32 Budget[4];
        int32 Cap[4];
        int32 Pulses;
        double StartOffset = 0;
    };

    const FWave Waves[] = {
        {TEXT("mill"), Reinforcements, {}, {}, {6,10,14,18}, {6,10,14,18}, 4},
        {TEXT("bridge1"), Reinforcements, Approaches, FirstBridgePack, {8,14,20,26}, {6,10,14,18}, 16, 6},
        {TEXT("bridge2"), Approaches, Reinforcements, SecondBridgePack, {10,18,26,34}, {6,11,16,21}, 16, 24},
        {TEXT("bridge3"), Reinforcements, Approaches, LastBridgePack, {12,22,32,42}, {7,12,17,22}, 17, 42},
        {TEXT("climb"), Climb, ClimbRear, ClimbPack, {10,18,26,34}, {7,12,17,22}, 11},
        {TEXT("lab"), Lab, LabRear, LabPack, {8,14,20,26}, {6,10,14,18}, 10},
        {TEXT("escape"), Service, Lab, EscapePack, {12,22,32,42}, {8,14,20,26}, 13},
        {TEXT("hold1"), West, East, FirstPack, {12,26,42,56}, {8,16,24,32}, 21, 4},
        {TEXT("hold2"), East, North, SecondPack, {16,32,50,68}, {9,18,27,36}, 21, 27},
        {TEXT("breach"), West, North, BreachPack, {14,30,46,64}, {10,20,30,40}, 21, 50},
        {TEXT("last"), East, West, LastPack, {14,30,46,60}, {10,22,33,44}, 14, 73}
    };
    static_assert(UE_ARRAY_COUNT(Waves) == LastWave + 1);

    using FBlackpineCrew = TArray<ADreyCharacter*, TInlineAllocator<4>>;

    void LivingCrew(UWorld* World, FBlackpineCrew& Crew)
    {
        for (auto It = World->GetPlayerControllerIterator(); It; ++It)
        {
            APlayerController* PC = It->Get();
            ADreyCharacter* Player = PC ? Cast<ADreyCharacter>(PC->GetPawn()) : nullptr;
            if (IsValid(Player) && Player->IsAlive())
            {
                Crew.Add(Player);
            }
        }
    }

    bool CrewNear(TConstArrayView<ADreyCharacter*> Crew, const FVector& Point, double Radius = 800)
    {
        return Crew.ContainsByPredicate([&](ADreyCharacter* Player)
        {
            return FVector::DistSquared2D(Player->GetActorLocation(), Point) <= Radius * Radius;
        });
    }

    // Ignore moving bodies as cover. Check every living viewpoint before using an approach.
    bool Concealed(TConstArrayView<ADreyCharacter*> Crew, const FVector& Feet, double Height)
    {
        const FVector Aim = Feet + FVector(0,0,Height);
        for (ADreyCharacter* Player : Crew)
        {
            const FVector Eye = Player->GetPawnViewLocation();
            if (FVector::DotProduct(Player->GetControlRotation().Vector(), (Aim - Eye).GetSafeNormal()) > 0.50 &&
                !Player->GetWorld()->LineTraceTestByObjectType(Eye, Aim, FCollisionObjectQueryParams(ECC_WorldStatic)))
            {
                return false;
            }
        }
        return true;
    }

    // Retire idle enemies left several encounters back. Never touch foragers, reveals or the boss.
    template<typename T>
    void Prune(TArray<TWeakObjectPtr<T>>& Actors, TConstArrayView<ADreyCharacter*> Crew, bool bAdvanced)
    {
        Actors.RemoveAllSwap([&](const TWeakObjectPtr<T>& Ref)
        {
            T* Enemy = Ref.Get();
            if (!Enemy)
            {
                return true;
            }
            return bAdvanced && !CrewNear(Crew, Enemy->GetActorLocation(), 11000) && Enemy->Destroy();
        });
    }

    bool CanWatch(ADreyCharacter* Player, ADreyNibbler* Subject)
    {
        const FVector Eye = Player->GetPawnViewLocation();
        const FVector Focus = Subject->GetActorLocation();
        if (FVector::DotProduct(Player->GetControlRotation().Vector(), (Focus-Eye).GetSafeNormal()) < 0.8)
        {
            return false;
        }
        FCollisionQueryParams Sight(SCENE_QUERY_STAT(BlackpineSight), false, Player);
        Sight.AddIgnoredActor(Subject);
        return !Player->GetWorld()->LineTraceTestByChannel(Eye, Focus, ECC_Visibility, Sight);
    }
}

ABlackpineEncounters::ABlackpineEncounters()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = 0.1f;
}

void ABlackpineEncounters::BeginPlay()
{
    Super::BeginPlay();
    if (GetNetMode() == NM_Client)
    {
        SetActorTickEnabled(false);
        return;
    }

    for (int32 I = 0; I < UE_ARRAY_COUNT(Hollow); ++I)
    {
        Foragers[I] = ADreySquirrel::Spawn(GetWorld(), Hollow[I].Start);
        if (!Foragers[I].IsValid())
        {
            UE_LOG(LogTemp, Warning, TEXT("Blackpine: failed to spawn forager %d"), I);
        }
    }
}

void ABlackpineEncounters::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    ADreyGameState* State = GetWorld()->GetGameState<ADreyGameState>();
    if (!State)
    {
        return;
    }
    const double Now = State->GetServerWorldTimeSeconds();
    if (State->Finished() || (State->DockedAt > 0 && State->SecondsLeft() <= 0))
    {
        SetActorTickEnabled(false);
        return;
    }

    FBlackpineCrew Crew;
    LivingCrew(GetWorld(), Crew);
    if (Crew.IsEmpty())
    {
        return;
    }

    for (int32 I = 0; I < UE_ARRAY_COUNT(Hollow); ++I)
    {
        if (ADreySquirrel* Animal = Foragers[I].Get())
        {
            for (ADreyCharacter* Player : Crew)
            {
                if (FVector::DistSquared2D(Player->GetActorLocation(), Animal->GetActorLocation()) <= 500.0*500.0)
                {
                    Animal->FleeTo(Hollow[I].Cover);
                    Foragers[I].Reset();
                    UE_LOG(LogTemp, Display, TEXT("Blackpine: flee %d"), I);
                    break;
                }
            }
        }
    }
    UpdateWaves(Crew, *State, Now);
    if (State->DockedAt <= 0 && !State->bCoreTaken)
    {
        UpdateTrails(Crew);
    }
}

void ABlackpineEncounters::UpdateTrails(TConstArrayView<ADreyCharacter*> Crew)
{
    for (int32 I = 0; I < UE_ARRAY_COUNT(Trails); ++I)
    {
        if (Turned[I])
        {
            if (CurrentWave < MillWave) UpdatePack(I, Crew);
            continue;
        }

        const FTrailTurn& Trail = Trails[I];
        for (ADreyCharacter* Player : Crew)
        {
            APlayerController* PC = Cast<APlayerController>(Player->GetController());
            const FVector Offset = Player->GetActorLocation() - Trail.Gate;
            const double Progress = FVector::DotProduct(Offset, Trail.Forward);
            // Stage before the gate. Allow a second look if a teammate occludes the first.
            if (!PC || Witnesses.Contains(PC) || Progress < -1600 || Progress > 2400 ||
                FMath::Abs(Offset.Z) > 550 || FMath::Abs(FVector::CrossProduct(Offset, Trail.Forward).Z) > 700)
            {
                continue;
            }
            if (!Subjects[I].IsValid())
            {
                Subjects[I] = ADreyNibbler::Spawn(GetWorld(), Trail.Feet);
            }
            ADreyNibbler* Subject = Subjects[I].Get();
            if (!Subject || Progress < 0 || !CanWatch(Player, Subject))
            {
                continue;
            }

            Turned[I] = true;
            PackReady[I] = GetWorld()->GetTimeSeconds() + FMath::FRandRange(6.f, 7.5f);
            for (ADreyCharacter* Viewer : Crew)
            {
                if (FVector::DistSquared(Viewer->GetActorLocation(), Subject->GetActorLocation()) < 4000.0*4000.0 &&
                    CanWatch(Viewer, Subject))
                {
                    Witnesses.Add(CastChecked<APlayerController>(Viewer->GetController()));
                }
            }
            Subject->BeginTurn(Player);
            UE_LOG(LogTemp, Display, TEXT("Blackpine: %s turn for %s at %.2f"),
                Trail.Name, *Player->GetName(), GetWorld()->GetTimeSeconds());
            break;
        }
    }
}

// Both the pulse and the mouth use the same live count, including animals still in the air.
void ABlackpineEncounters::UpdatePack(int32 Route, TConstArrayView<ADreyCharacter*> Crew)
{
    const double Now = GetWorld()->GetTimeSeconds();
    int32& Index = NextPack[Route];
    if (Index >= UE_ARRAY_COUNT(Packs[Route]) || Now < PackReady[Route]) return;
    const FPackSite& Site = Packs[Route][Index];
    const FVector Forward = Site.Forward.GetSafeNormal();
    int32 Strength = 0;
    double Lead = -DBL_MAX;
    for (const auto* Player : Crew)
    {
        const FVector Offset = Player->GetActorLocation() - Site.Centre;
        if (FMath::Abs(Offset.Y) > 2800 || FMath::Abs(Offset.Z) > 1100) continue;
        Lead = FMath::Max(Lead, Offset.Dot(Forward));
        if (Offset.SizeSquared2D() < 2800. * 2800.)
        {
            ++Strength;
        }
    }
    if (Lead > 1600) { ++Index; return; } // Never catch up missed groups at the mill.
    if (!Strength || Lead < -600) return;

    auto* Nav = UNavigationSystemV1::GetCurrent(GetWorld());
    if (!Nav) return;
    // Leave room to disengage. Survivors also count against the opening mill caps.
    int32 Active = 0;
    for (const auto& Ref : Swarm)
        if (Ref.IsValid() && FVector::Dist2D(Ref->GetActorLocation(), Site.Centre) < 6000) ++Active;
    const int32 Count = FMath::Min(FMath::RandRange(Site.Min, Site.Max) + 2 * (Strength - 1),
        6 + 2 * Strength - Active);
    const bool bFinal = Index == UE_ARRAY_COUNT(Packs[Route]) - 1;
    int32 Added = 0;
    bool bSpecial = false;
    int32 Front = 0;
    const auto AheadOfLead = [&](const FVector& Point)
    {
        return (Point - Site.Centre).Dot(Forward) - Lead;
    };
    const double Bank = FMath::RandBool() ? 1. : -1.;
    for (int32 Attempt = 0; Attempt < 72 && (Added < Count || (bFinal && !bSpecial && Count > 0)); ++Attempt)
    {
        // Search concealed verges first, then follow the bend out beyond the suit beam.
        const bool bVerge = Attempt < 20;
        const double Reach = bVerge ? FMath::FRandRange(1700.f, 3100.f) : FMath::FRandRange(4450.f, 5550.f);
        const double Across = bVerge ? FMath::FRandRange(280.f, 510.f) : FMath::FRandRange(70.f, 340.f);
        const FVector Sample = PackSample(Route, Site.Centre, Lead + Reach, Attempt % 2 ? Across * Bank : -Across * Bank);
        FNavLocation Spot;
        if (!Nav->ProjectPointToNavigation(Sample, Spot, FVector(170,170,650))) continue;
        FHitResult Floor;
        const FVector Lift(0,0,90);
        if (!GetWorld()->LineTraceSingleByObjectType(Floor, Spot.Location + Lift, Spot.Location - Lift,
            FCollisionObjectQueryParams(ECC_WorldStatic)) || Floor.ImpactNormal.Z < .74) continue;
        const FVector Feet = Floor.ImpactPoint;
        if (AheadOfLead(Feet) < 800 || CrewNear(Crew, Feet, 1050)) continue;
        // Measure actual separation after projection. A switchback can cut the sight distance sharply.
        const bool bDistant = !CrewNear(Crew, Feet, 4200);
        if (!bDistant && !Concealed(Crew, Feet, 53)) continue;
        if (bFinal && !bSpecial && !CrewNear(Crew, Feet, 1400) && (bDistant || Concealed(Crew, Feet, 100)))
        {
            if (auto* Enemy = ADreyHeavy::Spawn(*this, Feet, EKind::Springheel))
            {
                Specials.Add(Enemy);
                Front += AheadOfLead(Enemy->GetActorLocation()) > 0 ? 1 : 0;
                bSpecial = true;
                continue;
            }
        }
        if (Added >= Count) continue;
        if (auto* Mutant = ADreyNibbler::Spawn(GetWorld(), Feet, true))
        {
            Swarm.Add(Mutant);
            Front += AheadOfLead(Mutant->GetActorLocation()) > 0 ? 1 : 0;
            ++Added;
        }
    }
    if (!Added && !bSpecial)
    {
        PackReady[Route] = Now + .65;
        return;
    }
    ++Index;
    PackReady[Route] = Now + FMath::FRandRange(5.f, 7.f);
    UE_LOG(LogTemp, Display, TEXT("Blackpine: %s pack %d crew=%d released=%d springheel=%d t=%.2f front=%d rear=%d"),
        Trails[Route].Name, Index, Strength, Added, bSpecial, Now, Front, Added + int32(bSpecial) - Front);
}

int32 ABlackpineEncounters::SwarmRoom(TConstArrayView<ADreyCharacter*> Crew, int32& Nearby) const
{
    Nearby = 0;
    int32 Live = 0;
    for (const auto& Ref : Swarm)
    {
        if (const ADreyNibbler* Animal = Ref.Get())
        {
            ++Live;
            Nearby += CrewNear(Crew, Animal->GetActorLocation(), 9000) ? 1 : 0;
        }
    }
    for (const auto& Ref : Subjects)
    {
        if (Ref.IsValid() && Ref->IsHostile() && CrewNear(Crew, Ref->GetActorLocation(), 9000))
        {
            ++Nearby;
        }
    }
    const int32 Strength = FMath::Min(WaveCrew, Crew.Num());
    return Strength > 0 ? FMath::Min(Waves[CurrentWave].Cap[Strength - 1] - Nearby, 44 - Live) : 0;
}

int32 ABlackpineEncounters::BroodCapacity() const
{
    const ADreyGameState* State = GetWorld()->GetGameState<ADreyGameState>();
    if (GetNetMode() == NM_Client || CurrentWave < BreachWave || !State || State->Finished() ||
        State->DockedAt <= 0 || State->SecondsLeft() <= 0 || State->MatriarchBonus != EDreyBonus::Active)
    {
        return 0;
    }
    FBlackpineCrew Crew;
    LivingCrew(GetWorld(), Crew);
    int32 Nearby = 0;
    return FMath::Clamp(SwarmRoom(Crew, Nearby), 0, FMath::Min(WaveCrew, Crew.Num()) + 1);
}

bool ABlackpineEncounters::SpitNibbler(ADreyHeavy& Queen, FVector Mouth, FVector Aim, int32 Index, int32 Count)
{
    if (Count < 1 || Count > 5 || Index < 0 || Index >= Count || !IsValid(&Queen) ||
        Queen.GetWorld() != GetWorld() || Queen.Kind != EKind::Matriarch ||
        Queen.GetQueenAction() != EDreyQueenAction::Brood || BroodCapacity() == 0)
    {
        return false;
    }

    UWorld* World = GetWorld();
    auto* Nav = UNavigationSystemV1::GetCurrent(World);
    const double Gravity = -World->GetGravityZ();
    const FVector Origin = Queen.GetActorLocation();
    const FVector Forward = (Aim - Origin).GetSafeNormal2D();
    if (!Nav || Gravity <= 0 || Forward.IsNearlyZero())
    {
        return false;
    }

    FBlackpineCrew Crew;
    LivingCrew(World, Crew);
    const FVector Side(-Forward.Y, Forward.X, 0);
    const double Range = FVector::Dist2D(Aim, Origin);
    const double Lane = Index - .5 * (Count - 1);
    const double Spread = FMath::Clamp(Range * .13, 165., 265.);
    const double Minimum = FMath::Max(410., FVector::DotProduct(Mouth - Origin, Forward) + 75.);
    const double Reach = FMath::Min(2400., Range - 235. - FMath::Abs(Lane) * 32.);
    const FCollisionObjectQueryParams Terrain(ECC_WorldStatic);
    const FCollisionShape Body = FCollisionShape::MakeCapsule(19.f, 26.f);

    // Try a few positions in this animal's lane. Never snap the launch out of a blocked mouth.
    for (const FVector2D Offset : {FVector2D(0,0), FVector2D(-155,0), FVector2D(90,0),
                                   FVector2D(-80,82), FVector2D(-80,-82), FVector2D(-375,0)})
    {
        const double Along = FMath::Max(Minimum, Reach + Offset.X);
        FVector Point = Origin + Forward * Along + Side * (Lane * Spread + Offset.Y);
        Point.Z = Aim.Z;
        FHitResult Floor;
        FNavLocation Projected;
        if (!World->LineTraceSingleByObjectType(Floor, Point + FVector(0,0,110), Point - FVector(0,0,260), Terrain) ||
            Floor.ImpactNormal.Z < .74 || CrewNear(Crew, Floor.ImpactPoint, 115) ||
            !Nav->ProjectPointToNavigation(Floor.ImpactPoint, Projected, FVector(65,65,80)) ||
            FVector::DistSquared(Projected.Location, Floor.ImpactPoint) > 70. * 70.)
        {
            continue;
        }

        const FVector Landing = Floor.ImpactPoint + FVector(0,0,32);
        const double Drop = Mouth.Z - Landing.Z;
        if (Drop <= 0 || World->OverlapBlockingTestByChannel(Landing, FQuat::Identity, ECC_Pawn, Body))
        {
            continue;
        }

        // Solve for flight time at the measured mouth height. Stagger the apex across the fan.
        const double Lift = 255. + 43. * FMath::Abs(Lane);
        const double Duration = (Lift + FMath::Sqrt(Lift * Lift + 2. * Gravity * Drop)) / Gravity;
        FVector Velocity = (Landing - Mouth) / Duration;
        Velocity.Z = Lift;
        FVector From = Mouth;
        bool bBlocked = false;
        for (int32 Step = 1; Step <= 10; ++Step)
        {
            const double T = Duration * Step / 10.;
            const FVector To = Mouth + Velocity * T - FVector(0,0,.5 * Gravity * T * T);
            if (World->SweepTestByObjectType(From, To, FQuat::Identity, Terrain, Body))
            {
                bBlocked = true;
                break;
            }
            From = To;
        }
        if (bBlocked)
        {
            continue;
        }

        if (ADreyNibbler* Animal = ADreyNibbler::LaunchBrood(World, Mouth, Velocity))
        {
            Swarm.Add(Animal);
            ++TotalReleased;
            int32 Nearby = 0;
            SwarmRoom(Crew, Nearby);
            PeakNearby = FMath::Max(PeakNearby, Nearby);
            UE_LOG(LogTemp, Display, TEXT("Blackpine: brood launch %s %d/%d mouth=%s landing=%s flight=%.3f nearby=%d total=%d t=%.3f"),
                *Animal->GetName(), Index + 1, Count, *Mouth.ToString(), *Floor.ImpactPoint.ToString(),
                Duration, Nearby, TotalReleased, World->GetTimeSeconds());
            return true;
        }
        break;
    }
    UE_LOG(LogTemp, Verbose, TEXT("Blackpine: no safe brood arc %d/%d"), Index + 1, Count);
    return false;
}

void ABlackpineEncounters::UpdateWaves(TConstArrayView<ADreyCharacter*> Crew, ADreyGameState& State, double Now)
{
    // The most advanced eligible event wins, including on a hitch or a split arrival.
    int32 Event = CurrentWave;
    double Started = Now;
    if (State.DockedAt > 0)
    {
        Event = LastWave;
        while (Event >= FirstHold && Now < State.DockedAt + Waves[Event].StartOffset)
        {
            --Event;
        }
        if (Event < FirstHold)
        {
            return;
        }
        Started = State.DockedAt + Waves[Event].StartOffset;
    }
    else if (State.bCoreTaken)
    {
        if (CurrentWave < EscapeWave && !CrewNear(Crew, FVector(55000,-15100,3600)))
        {
            return;
        }
        Event = EscapeWave;
    }
    else if (State.bBridgeOpen && CrewNear(Crew, FVector(50263,-15168,3600)))
    {
        Event = LabWave;
    }
    else if (State.bBridgeOpen && CurrentWave < ClimbWave && CrewNear(Crew, FVector(37093,-4211,812)))
    {
        Event = ClimbWave;
    }
    else if (CurrentWave < MillWave)
    {
        int32 InYard = 0;
        for (ADreyCharacter* Player : Crew)
        {
            InYard += Yard.IsInsideOrOn(Player->GetActorLocation()) ? 1 : 0;
        }
        if (InYard == 0 && !State.Relays)
        {
            return;
        }
        if (RegroupUntil < 0)
        {
            RegroupUntil = Now + 12.0;
        }
        if (InYard < Crew.Num() && Now < RegroupUntil && !State.Relays)
        {
            return;
        }
        Event = MillWave;
        Started = Now + 1.5;
    }
    else if (State.BridgeStartedAt > 0 && CurrentWave < ClimbWave)
    {
        if (State.bBridgeOpen || Now >= State.BridgeStartedAt + ADreyGameState::BridgeDuration)
        {
            return;
        }
        // Absolute start times keep the last release inside the descent after a wipe or hitch.
        for (int32 I = FirstBridge; I <= LastBridge; ++I)
        {
            const double DueAt = State.BridgeStartedAt + Waves[I].StartOffset;
            if (DueAt > Now) break;
            Event = I;
            Started = DueAt;
        }
    }

    const int32 Living = FMath::Min(Crew.Num(), 4);
    if (Event > CurrentWave)
    {
        CurrentWave = Event;
        WaveStarted = Started;
        WaveCrew = Living;
        Released = 0;
        LastPulse = -1;
        NextSpecial = 0;
        bRetired = false;
        const FWave& NewWave = Waves[Event];
        if (Event == MillWave)
        {
            State.PlayMillWarning(FVector(26000,-5400,650), Now);
            UE_LOG(LogTemp, Display, TEXT("Blackpine: mill warning at %.2f, crew %d, budget %d"),
                Now, Living, NewWave.Budget[Living - 1]);
        }
        UE_LOG(LogTemp, Display, TEXT("Blackpine: wave %s at %.2f, crew %d, budget %d, dock +%.2f"),
            NewWave.Name, Now, Living, NewWave.Budget[Living - 1], State.DockedAt > 0 ? Now - State.DockedAt : 0.0);
    }
    if (CurrentWave < 0 || bRetired || Now < WaveStarted)
    {
        return;
    }

    const FWave& Wave = Waves[CurrentWave];
    const int32 Pulse = FMath::FloorToInt((Now - WaveStarted) / (CurrentWave == MillWave ? 1.5 : 1.0));
    if (Pulse <= LastPulse)
    {
        return;
    }
    const int32 Budget = Wave.Budget[WaveCrew - 1];
    const bool bDeparted = CurrentWave == MillWave ? !CrewNear(Crew, Yard.GetCenter(), 4000)
        : CurrentWave > LastBridge && CurrentWave < FirstHold && !CrewNear(Crew, Wave.Primary[0], 9000);
    if (Pulse >= Wave.Pulses || bDeparted)
    {
        bRetired = true;
        UE_LOG(LogTemp, Display, TEXT("Blackpine: retired %s remaining %d"), Wave.Name, Budget - Released);
        return;
    }

    Prune(Swarm, Crew, LastPulse < 0);
    Prune(Specials, Crew, LastPulse < 0);
    LastPulse = Pulse;
    const int32 Strength = FMath::Min(WaveCrew, Living);
    const int32 Cap = Wave.Cap[Strength - 1];

    // Specials have their own stagger and a short placement window. The bonus gets its own slot.
    while (Wave.Specials.IsValidIndex(NextSpecial) && Wave.Specials[NextSpecial].Second <= Pulse)
    {
        const FSpecial& Order = Wave.Specials[NextSpecial];
        const bool bBoss = Order.Kind == EKind::Matriarch;
        if (WaveCrew < Order.MinCrew || (!bBoss && Pulse >= Order.Second + 3))
        {
            ++NextSpecial;
            continue;
        }
        FVector Feet = Order.Feet;
        if (bBoss)
        {
            if (CrewNear(Crew, SouthGap))
            {
                Feet += FVector(0,-1100,9);
            }
        }
        else
        {
            // Round up from the capsule crown including the 4 cm spawn lift.
            const double CoverHeight = Order.Kind == EKind::Springheel ? 100.0 : 200.0;
            if (Strength < Order.MinCrew || Specials.Num() >= Strength || !CrewNear(Crew, Feet, 8300) ||
                CrewNear(Crew, Feet, 1400) || (CrewNear(Crew, Feet, 2800) && !Concealed(Crew, Feet, CoverHeight)))
            {
                break;
            }
        }
        if (ADreyHeavy* Enemy = ADreyHeavy::Spawn(*this, Feet, Order.Kind))
        {
            if (!bBoss)
            {
                Specials.Add(Enemy);
            }
            ++NextSpecial;
            UE_LOG(LogTemp, Display, TEXT("Blackpine: %s heavy at %s, time %.2f"), Wave.Name, *Feet.ToString(), Now);
        }
        break;
    }

    int32 Nearby = 0;
    // Hold 2 grows by only 1..4 slots at breach. Leave one more for a complete first volley.
    const int32 Reserve = CurrentWave == SecondHold ? 1 :
        (CurrentWave >= BreachWave && State.MatriarchBonus == EDreyBonus::Active ? Strength + 1 : 0);
    const int32 Slots = SwarmRoom(Crew, Nearby) - Reserve;

    // Meter the roster across its window. A stalled crew can recover only one small group per tick.
    const int32 Due = ((Pulse + 1) * Budget + Wave.Pulses - 1) / Wave.Pulses;
    const int32 Limit = FMath::Min3(Due - Released, Slots, Strength + 1);
    int32 Added = 0;
    if (Limit > 0)
    {
        TArray<FVector, TInlineAllocator<8>> Hidden;
        TArray<FVector, TInlineAllocator<8>> Distant;
        auto Gather = [&](TConstArrayView<FVector> Points)
        {
            for (int32 I = 0; I < Points.Num(); ++I)
            {
                const FVector Feet = Points[(I + Pulse / 2) % Points.Num()];
                if (CrewNear(Crew, Feet, 1000) || !CrewNear(Crew, Feet, 8200) ||
                    Specials.ContainsByPredicate([&](const TWeakObjectPtr<ADreyHeavy>& Enemy)
                    {
                        return FVector::DistSquared2D(Feet, Enemy->GetActorLocation()) < 150 * 150;
                    }))
                {
                    continue;
                }
                if (Concealed(Crew, Feet, 53))
                {
                    Hidden.Add(Feet);
                }
                else if (!CrewNear(Crew, Feet, CurrentWave <= LastBridge ? 2000 : 2800))
                {
                    Distant.Add(Feet);
                }
            }
        };
        Gather(Pulse % 2 ? Wave.Flank : Wave.Primary);
        Gather(Pulse % 2 ? Wave.Primary : Wave.Flank);
        Hidden.Append(Distant);
        for (const FVector& Feet : Hidden)
        {
            if (ADreyNibbler* Mutant = ADreyNibbler::Spawn(GetWorld(), Feet, true))
            {
                Swarm.Add(Mutant);
                if (++Added == Limit)
                {
                    break;
                }
            }
        }
    }
    Released += Added;
    TotalReleased += Added;
    Nearby += Added;
    PeakNearby = FMath::Max(PeakNearby, Nearby);
    UE_LOG(LogTemp, Display, TEXT("Blackpine: %s released %d, remaining %d, nearby %d/%d, peak %d, total %d, specials %d, t %.2f"),
        Wave.Name, Added, Budget - Released, Nearby, Cap, PeakNearby, TotalReleased, Specials.Num(), Now);
    if (Released == Budget && NextSpecial == Wave.Specials.Num())
    {
        bRetired = true;
    }
}
