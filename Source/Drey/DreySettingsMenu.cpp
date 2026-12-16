#include "DreySettings.h"

#include "DreyGameState.h"
#include "DreySteam.h"
#include "Engine/GameInstance.h"
#include "Kismet/GameplayStatics.h"
#include "Algo/IndexOf.h"
#include "Orbital/OrbitalGameMode.h"
#include "Orbital/DreyCrewComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "UnrealClient.h"
#include "Widgets/SLeafWidget.h"

namespace DreyMenu
{
    enum class ETab { Session, Keys, Gameplay, Graphics, Audio };
    enum class EDialog { None, Capture, Swap, Defaults, Display, Return, Quit };
    constexpr const TCHAR* Tabs[] = {TEXT("SESSION"), TEXT("KEYBINDS"), TEXT("GAMEPLAY"), TEXT("GRAPHICS"), TEXT("AUDIO")};
    constexpr const TCHAR* Gameplay[] = {TEXT("MOUSE SENSITIVITY"), TEXT("FOCUS SENSITIVITY"), TEXT("INVERT VERTICAL LOOK"),
        TEXT("INVERT HORIZONTAL LOOK"), TEXT("FIELD OF VIEW"), TEXT("CAMERA SHAKE"), TEXT("SPRINT")};
    constexpr const TCHAR* Graphics[] = {TEXT("DISPLAY MODE"), TEXT("RESOLUTION"), TEXT("FRAME LIMIT"), TEXT("VSYNC"),
        TEXT("QUALITY PRESET"), TEXT("SHADOWS"), TEXT("TEXTURES"), TEXT("FOG"), TEXT("REFLECTIONS"), TEXT("MOTION BLUR")};
    constexpr const TCHAR* Audio[] = {TEXT("MASTER"), TEXT("AMBIENCE"), TEXT("MUSIC"), TEXT("SFX")};
    constexpr const TCHAR* Quality[] = {TEXT("LOW"), TEXT("MEDIUM"), TEXT("HIGH"), TEXT("EPIC"), TEXT("CINEMATIC")};
    constexpr const TCHAR* Modes[] = {TEXT("FULLSCREEN"), TEXT("BORDERLESS"), TEXT("WINDOWED")};
    constexpr int32 Limits[] = {0, 30, 60, 90, 120, 144, 165, 240};
    constexpr int32 KeyRows = (FDreyPreferences::NumKeys + 1) / 2;
    constexpr int32 Counts[] = {3, FDreyPreferences::NumKeys, UE_ARRAY_COUNT(Gameplay), UE_ARRAY_COUNT(Graphics), UE_ARRAY_COUNT(Audio)};
    constexpr float BarStart = 738, BarEnd = 1350;

    struct FDisplay
    {
        EWindowMode::Type Mode = EWindowMode::Windowed;
        FIntPoint Size;
        bool operator==(const FDisplay&) const = default;

        void Request() const
        {
            UGameUserSettings::RequestResolutionChange(Size.X, Size.Y, Mode, false);
        }
    };

    struct FGraphics
    {
        FDisplay Display;
        int32 Limit, Preset, Shadows, Textures, Reflections;
        bool bVSync;
        bool bChangedPreset = false;

        void SetPreset(int32 Level, FDreyPreferences& Options)
        {
            bChangedPreset = true;
            Preset = Textures = Reflections = Options.Fog = Level;
            Shadows = FDreyPreferences::PresetShadows(Level);
        }

        void Apply() const
        {
            auto* User = UGameUserSettings::GetGameUserSettings();
            User->SetFullscreenMode(Display.Mode);
            User->SetScreenResolution(Display.Size);
            User->ConfirmVideoMode();
            User->SetVSyncEnabled(bVSync);
            User->SetFrameRateLimit(Limit);
            if (bChangedPreset) User->SetOverallScalabilityLevel(Preset);
            User->SetShadowQuality(Shadows);
            User->SetTextureQuality(Textures);
            User->SetReflectionQuality(Reflections);
            User->ApplyNonResolutionSettings();
            User->SaveSettings();
        }
    };

    FGeometry Frame(const FGeometry& View)
    {
        const FVector2f Board(1600, 900);
        const FVector2f Size(View.GetLocalSize());
        const float Scale = FMath::Min(Size.X / Board.X, Size.Y / Board.Y);
        return View.MakeChild(Board, FSlateLayoutTransform(Scale, (Size - Board * Scale) * .5f));
    }

    bool Leaving(UWorld* World)
    {
        if (auto* Mission = World->GetGameState<ADreyGameState>()) return Mission->Finished();
        if (auto* Lobby = World->GetGameState<AOrbitalGameState>()) return Lobby->Phase == EOrbitalPhase::Descent;
        return true;
    }
}

class SDreySettings final : public SLeafWidget
{
    using ETab = DreyMenu::ETab;
    using EDialog = DreyMenu::EDialog;

    TWeakObjectPtr<APlayerController> Owner;
    TWeakPtr<SWidget> Lobby;
    TWeakObjectPtr<UDreySettings> Settings;
    FDreyPreferences Draft;
    DreyMenu::FGraphics Video;
    DreyMenu::FDisplay Original;
    TArray<FIntPoint> Resolutions;
    ETab Tab = ETab::Session;
    EDialog Dialog = EDialog::None;
    int32 Row = 0;
    int32 Conflict = INDEX_NONE;
    bool bDragging = false;
    bool bPausedByMenu = false;
    double Deadline = 0;
    FString Notice;
    FString Callsign;

public:
    SLATE_BEGIN_ARGS(SDreySettings) {}
    SLATE_END_ARGS()

    void Construct(const FArguments&, APlayerController* PC, TSharedPtr<SWidget> ReturnFocus)
    {
        Owner = PC;
        Lobby = ReturnFocus;
        if (!ReturnFocus && PC->GetNetMode() == NM_Standalone && !PC->GetWorld()->IsPaused())
            bPausedByMenu = PC->SetPause(true);
        int32 Seat = INDEX_NONE;
        if (const auto* Pilot = Cast<AOrbitalController>(PC)) Seat = Pilot->SeatIndex;
        else if (const APawn* Pawn = PC->GetPawn())
        {
            if (const auto* Suit = Pawn->FindComponentByClass<UDreyCrewComponent>()) Seat = Suit->GetSuitIndex();
        }
        static constexpr const TCHAR* Suits[] = { TEXT("ASH"), TEXT("FINCH"), TEXT("ROOK"), TEXT("PIP") };
        if (uint32(Seat) < UE_ARRAY_COUNT(Suits)) Callsign = FString(TEXT("   /   ")) + Suits[Seat];
        Settings = PC->GetWorld()->GetSubsystem<UDreySettings>();
        Draft = Settings->Get();
        const auto* User = UGameUserSettings::GetGameUserSettings();
        const FViewport* Screen = PC->GetWorld()->GetGameViewport()->Viewport;
        Original = {Screen->GetWindowMode(), Screen->GetSizeXY()};
        // Identify the base preset separately from the three editable Unreal quality groups.
        auto Base = User->ScalabilityQuality;
        Base.ShadowQuality = Base.TextureQuality = Base.ReflectionQuality = Base.ViewDistanceQuality;
        Video = {Original, FMath::RoundToInt(User->GetFrameRateLimit()), Base.GetSingleQualityLevel(),
            User->GetShadowQuality(), User->GetTextureQuality(), User->GetReflectionQuality(), User->IsVSyncEnabled()};
        UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
        const FIntPoint Desktop = User->GetDesktopResolution();
        Resolutions.RemoveAll([](FIntPoint R) { return R.X < 1024 || R.Y < 600; });
        for (FIntPoint R : {FIntPoint(1280,720), FIntPoint(1600,900), FIntPoint(1920,1080), Desktop})
            if (R.X > 0 && R.Y > 0 && R.X <= Desktop.X && R.Y <= Desktop.Y) Resolutions.AddUnique(R);
        Resolutions.AddUnique(Original.Size);
        Resolutions.Sort([](FIntPoint A, FIntPoint B){ return A.X == B.X ? A.Y < B.Y : A.X < B.X; });
        ForceVolatile(true);
    }

    virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1600, 900); }
    virtual bool SupportsKeyboardFocus() const override { return true; }

    virtual void Tick(const FGeometry&, double, float) override
    {
        if (!Settings.IsValid()) return;
        if (!Owner.IsValid() || DreyMenu::Leaving(Owner->GetWorld())) Settings->Close();
        else if (Dialog == EDialog::Display && FPlatformTime::Seconds() >= Deadline) CancelDialog();
    }

    void Dismiss(UWorld* World)
    {
        if (Dialog == EDialog::Display) Original.Request();
        if (HasMouseCapture()) FSlateApplication::Get().ReleaseAllPointerCapture();
        if (auto* Viewport = World->GetGameViewport()) Viewport->RemoveViewportWidgetContent(AsShared());
        if (World->bIsTearingDown || !Owner.IsValid()) return;
        Settings->Get().Mix(World);
        if (bPausedByMenu) Owner->SetPause(false);
        Owner->FlushPressedKeys();
        if (TSharedPtr<SWidget> Back = Lobby.Pin())
        {
            Owner->SetInputMode(FInputModeGameAndUI().SetWidgetToFocus(Back).SetHideCursorDuringCapture(false)
                .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
        }
        else
        {
            Owner->SetShowMouseCursor(false);
            Owner->SetInputMode(FInputModeGameOnly());
        }
    }

    virtual int32 OnPaint(const FPaintArgs&, const FGeometry&, const FSlateRect&, FSlateWindowElementList&,
        int32, const FWidgetStyle&, bool) const override;
    virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent&) override;
    virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override;
    virtual FReply OnMouseMove(const FGeometry&, const FPointerEvent&) override;
    virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override
    {
        bDragging = false;
        return FReply::Handled().ReleaseMouseCapture();
    }
    virtual void OnMouseCaptureLost(const FCaptureLostEvent&) override { bDragging = false; }
    virtual FReply OnMouseWheel(const FGeometry&, const FPointerEvent& Event) override
    {
        if (!bDragging && Dialog == EDialog::None && Tab != ETab::Keys) Change(Event.GetWheelDelta() > 0 ? 1 : -1);
        return FReply::Handled();
    }

private:
    template<typename Pointer>
    struct TSlider
    {
        Pointer Value;
        int32 Min;
        int32 Max;
    };

    template<typename Preferences>
    auto Slider(int32 I, Preferences& Edit) const -> TSlider<decltype(&Edit.Shake)>
    {
        if (Tab == ETab::Audio) return {&Edit.Volume[I], 0, 100};
        if (Tab == ETab::Gameplay)
        {
            if (I == 0) return {&Edit.Sensitivity, 5, 200};
            if (I == 1) return {&Edit.FocusSensitivity, 5, 200};
            if (I == 4) return {&Edit.FieldOfView, 65, 110};
            if (I == 5) return {&Edit.Shake, 0, 100};
        }
        return {};
    }

    void SelectTab(int32 Index)
    {
        constexpr int32 NumTabs = UE_ARRAY_COUNT(DreyMenu::Tabs);
        Tab = ETab((Index + NumTabs) % NumTabs);
        Row = 0;
        Notice.Reset();
    }

    void Bind(FKey Key)
    {
        if (!Draft.CanBind(Key))
        {
            Notice = TEXT("UNAVAILABLE KEY. PRESS ANOTHER KEY OR ESC.");
            return;
        }
        Notice.Reset();
        for (int32 I = 0; I < Draft.NumKeys; ++I)
        {
            if (I != Row && Draft.Keys[I] == Key)
            {
                Conflict = I;
                Dialog = EDialog::Swap;
                return;
            }
        }
        Draft.Keys[Row] = Key;
        Dialog = EDialog::None;
    }

    void Apply()
    {
        if (Dialog != EDialog::Display && !(Video.Display == Original))
        {
            Dialog = EDialog::Display;
            Deadline = FPlatformTime::Seconds() + 15;
            Video.Display.Request();
            return;
        }
        Dialog = EDialog::None;
        Video.Apply();
        Settings->Commit(Owner.Get(), Draft);
        Settings->Close();
    }

    void CancelDialog()
    {
        if (Dialog == EDialog::Display)
        {
            Original.Request();
            Video.Display = Original;
        }
        Dialog = EDialog::None;
        Notice.Reset();
    }

    int32 RowCount() const
    {
        if (Tab == ETab::Session && Lobby.IsValid()) return 2;
        return DreyMenu::Counts[int32(Tab)];
    }

    void SessionAction()
    {
        if (Row == 0) Settings->Close();
        else Dialog = Row == 1 && !Lobby.IsValid() ? EDialog::Return : EDialog::Quit;
    }

    void Confirm()
    {
        if (Dialog == EDialog::Return || Dialog == EDialog::Quit)
        {
            APlayerController* PC = Owner.Get();
            if (!PC || DreyMenu::Leaving(PC->GetWorld())) return;
            const bool bQuit = Dialog == EDialog::Quit;
            Settings->Close(); // Restore input, audio and the standalone clock before travel.
            if (bQuit)
            {
                UKismetSystemLibrary::QuitGame(PC, PC, EQuitPreference::Quit, false);
            }
            else if (PC->GetNetMode() == NM_Client)
            {
                auto* Steam = PC->GetGameInstance()->GetSubsystem<UDreySteam>();
                if (Steam->Party() == UDreySteam::EParty::Guest) Steam->Leave();
                else UGameplayStatics::OpenLevel(PC, TEXT("/Game/Orbital/Maps/L_Orbital"));
            }
            else if (auto* Mission = PC->GetWorld()->GetGameState<ADreyGameState>())
            {
                Mission->ReturnToLobby();
            }
            return;
        }
        if (Dialog == EDialog::Display) { Apply(); return; }
        if (Dialog == EDialog::Swap) Swap(Draft.Keys[Row], Draft.Keys[Conflict]);
        if (Dialog == EDialog::Defaults)
        {
            const FDreyPreferences Defaults;
            if (Tab == ETab::Keys)
            {
                for (int32 I = 0; I < Draft.NumKeys; ++I) Draft.Keys[I] = Defaults.Keys[I];
            }
            if (Tab == ETab::Gameplay)
            {
                Draft.Sensitivity = Defaults.Sensitivity;
                Draft.FocusSensitivity = Defaults.FocusSensitivity;
                Draft.FieldOfView = Defaults.FieldOfView;
                Draft.Shake = Defaults.Shake;
                Draft.bInvertX = Draft.bInvertY = Draft.bToggleSprint = false;
            }
            if (Tab == ETab::Graphics)
            {
                Video.Display = {EWindowMode::WindowedFullscreen, UGameUserSettings::GetGameUserSettings()->GetDesktopResolution()};
                Video.Limit = 0;
                Video.bVSync = false;
                Video.SetPreset(2, Draft);
                Draft.bBlur = false;
            }
            if (Tab == ETab::Audio)
            {
                for (int32 I = 0; I < UE_ARRAY_COUNT(Draft.Volume); ++I) Draft.Volume[I] = Defaults.Volume[I];
                Draft.Mix(Owner->GetWorld());
            }
        }
        Dialog = EDialog::None;
    }

    void Change(int32 Direction, TOptional<float> Ratio = {});
    FString Value(int32 I) const;
    int32 RowAt(FVector2D Point) const;
};

void SDreySettings::Change(int32 Direction, TOptional<float> Ratio)
{
    using namespace DreyMenu;
    const auto Bar = Slider(Row, Draft);
    if (Bar.Value)
    {
        const int32 Step = Tab == ETab::Gameplay && Row < 2 ? 5 : 1;
        *Bar.Value = Ratio.IsSet()
            ? FMath::RoundToInt(FMath::Lerp(float(Bar.Min), float(Bar.Max), FMath::Clamp(Ratio.GetValue(), 0.f, 1.f)))
            : FMath::Clamp(*Bar.Value + Step * Direction, Bar.Min, Bar.Max);
        if (Tab == ETab::Audio) Draft.Mix(Owner->GetWorld());
        return;
    }
    if (Tab == ETab::Gameplay)
    {
        if (Row == 2) Draft.bInvertY = !Draft.bInvertY;
        if (Row == 3) Draft.bInvertX = !Draft.bInvertX;
        if (Row == 6) Draft.bToggleSprint = !Draft.bToggleSprint;
        return;
    }
    if (Tab != ETab::Graphics) return;
    auto Next = [Direction](int32 Index, int32 Count) { return (Index + Count + Direction) % Count; };
    const auto Desktop = UGameUserSettings::GetGameUserSettings()->GetDesktopResolution();
    auto& Display = Video.Display;
    switch (Row)
    {
    case 0:
        Display.Mode = EWindowMode::Type(Next(Display.Mode, 3));
        if (Display.Mode == EWindowMode::WindowedFullscreen) Display.Size = Desktop;
        else if (Display.Mode == Original.Mode) Display.Size = Original.Size;
        break;
    case 1:
        if (Display.Mode != EWindowMode::WindowedFullscreen)
            Display.Size = Resolutions[Next(Resolutions.IndexOfByKey(Display.Size), Resolutions.Num())];
        break;
    case 2:
        Video.Limit = Limits[Next(Algo::IndexOf(Limits, Video.Limit), UE_ARRAY_COUNT(Limits))];
        break;
    case 3: Video.bVSync = !Video.bVSync; break;
    case 4: Video.SetPreset(Next(Video.Preset, 4), Draft); break;
    case 5: Video.Shadows = Next(Video.Shadows, 4); break;
    case 6: Video.Textures = Next(Video.Textures, 4); break;
    case 7: Draft.Fog = Next(Draft.Fog, 4); break;
    case 8: Video.Reflections = Next(Video.Reflections, 4); break;
    case 9: Draft.bBlur = !Draft.bBlur; break;
    }
}

FString SDreySettings::Value(int32 I) const
{
    using namespace DreyMenu;
    auto Toggle = [](bool bOn) { return bOn ? TEXT("ON") : TEXT("OFF"); };
    if (Tab == ETab::Keys) return Draft.Label(Draft.Keys[I]);
    if (Tab == ETab::Audio) return FString::Printf(TEXT("%d%%"), Draft.Volume[I]);
    if (Tab == ETab::Gameplay)
    {
        switch (I)
        {
        case 0: return FString::Printf(TEXT("%.2f"), Draft.Sensitivity / 100.);
        case 1: return FString::Printf(TEXT("%.2f"), Draft.FocusSensitivity / 100.);
        case 2: return Toggle(Draft.bInvertY);
        case 3: return Toggle(Draft.bInvertX);
        case 4: return FString::Printf(TEXT("%d°"), Draft.FieldOfView);
        case 5: return FString::Printf(TEXT("%d%%"), Draft.Shake);
        case 6: return Draft.bToggleSprint ? TEXT("TOGGLE") : TEXT("HOLD");
        }
    }
    auto Level = [](int32 N) { return Quality[FMath::Clamp(N, 0, 4)]; };
    switch (I)
    {
    case 0: return Modes[Video.Display.Mode];
    case 1: return FString::Printf(TEXT("%d x %d"), Video.Display.Size.X, Video.Display.Size.Y);
    case 2: return Video.Limit ? FString::Printf(TEXT("%d FPS"), Video.Limit) : FString(TEXT("UNLIMITED"));
    case 3: return Toggle(Video.bVSync);
    case 4: return Video.Preset >= 0 && Video.Shadows == FDreyPreferences::PresetShadows(Video.Preset) &&
        Video.Textures == Video.Preset && Draft.Fog == Video.Preset && Video.Reflections == Video.Preset
        ? Level(Video.Preset) : TEXT("CUSTOM");
    case 5: return Level(Video.Shadows);
    case 6: return Level(Video.Textures);
    case 7: return Level(Draft.Fog);
    case 8: return Level(Video.Reflections);
    default: return Toggle(Draft.bBlur);
    }
}

FReply SDreySettings::OnKeyDown(const FGeometry&, const FKeyEvent& Event)
{
    using namespace DreyMenu;
    const FKey Key = Event.GetKey();
    if (bDragging) return FReply::Handled();
    const bool bArrow = Key == EKeys::Left || Key == EKeys::Right || Key == EKeys::Up || Key == EKeys::Down;
    if (Event.IsRepeat() && (!bArrow || Dialog != EDialog::None)) return FReply::Handled();
    if (Dialog != EDialog::None)
    {
        if (Key == EKeys::Escape) CancelDialog();
        else if (Dialog == EDialog::Capture) Bind(Key);
        else if (Key == EKeys::Enter) Confirm();
        return FReply::Handled();
    }
    const int32 Count = RowCount();
    if (Key == EKeys::Escape) Settings->Close();
    else if (Tab == ETab::Session && (Key == EKeys::Enter || Key == EKeys::SpaceBar)) SessionAction();
    else if (Key == EKeys::Enter) Apply();
    else if (Key == EKeys::R && Tab != ETab::Session) Dialog = EDialog::Defaults;
    else if (Key == EKeys::Tab) SelectTab(int32(Tab) + (Event.IsShiftDown() ? -1 : 1));
    else if (Key == EKeys::One) SelectTab(0);
    else if (Key == EKeys::Two) SelectTab(1);
    else if (Key == EKeys::Three) SelectTab(2);
    else if (Key == EKeys::Four) SelectTab(3);
    else if (Key == EKeys::Five) SelectTab(4);
    else if (Key == EKeys::Up || Key == EKeys::Down)
        Row = (Row + Count + (Key == EKeys::Up ? -1 : 1)) % Count;
    else if (Tab == ETab::Keys)
    {
        if (Key == EKeys::Delete) Bind(FDreyPreferences().Keys[Row]);
        else if (Key == EKeys::SpaceBar) Dialog = EDialog::Capture;
        else if (Key == EKeys::Left || Key == EKeys::Right) Row = Row < DreyMenu::KeyRows ? FMath::Min(Row + DreyMenu::KeyRows, Count - 1) : Row - DreyMenu::KeyRows;
    }
    else if (Key == EKeys::Left || Key == EKeys::Right || Key == EKeys::SpaceBar)
        Change(Key == EKeys::Left ? -1 : 1);
    return FReply::Handled();
}

namespace DreyMenu
{
    constexpr float Top = 254;
    constexpr float Heights[] = {101, 62, 62, 46, 101};
    constexpr float TabWidth = (1526.f - 74.f) / UE_ARRAY_COUNT(Tabs);
}

int32 SDreySettings::RowAt(FVector2D Point) const
{
    using namespace DreyMenu;
    if (Point.X < 74 || Point.X > 1526 || Point.Y < Top) return INDEX_NONE;
    int32 Index = FMath::FloorToInt((Point.Y - Top) / Heights[int32(Tab)]);
    if (Tab == ETab::Keys)
    {
        if (Index >= DreyMenu::KeyRows || FMath::Abs(Point.X - 800) < 24) return INDEX_NONE;
        if (Point.X > 800) Index += DreyMenu::KeyRows;
    }
    return Index < RowCount() ? Index : INDEX_NONE;
}

FReply SDreySettings::OnMouseMove(const FGeometry& View, const FPointerEvent& Event)
{
    const auto P = DreyMenu::Frame(View).AbsoluteToLocal(Event.GetScreenSpacePosition());
    if (bDragging && HasMouseCapture())
        Change(0, float((P.X - DreyMenu::BarStart) / (DreyMenu::BarEnd - DreyMenu::BarStart)));
    else if (Dialog == EDialog::None && !Event.GetCursorDelta().IsNearlyZero())
    {
        const int32 Index = RowAt(P);
        if (Index != INDEX_NONE) Row = Index;
    }
    return FReply::Handled();
}

FReply SDreySettings::OnMouseButtonDown(const FGeometry& View, const FPointerEvent& Event)
{
    using namespace DreyMenu;
    if (bDragging) return FReply::Handled();
    const FKey Button = Event.GetEffectingButton();
    const auto P = Frame(View).AbsoluteToLocal(Event.GetScreenSpacePosition());
    if (Dialog != EDialog::None)
    {
        if (Button == EKeys::LeftMouseButton && P.Y > 726 && P.Y < 798 && P.X >= 1310) CancelDialog();
        else if (Dialog == EDialog::Capture) Bind(Button);
        else if (Button == EKeys::LeftMouseButton && P.Y > 726 && P.Y < 798 && P.X >= 930) Confirm();
        return FReply::Handled();
    }
    if (Button != EKeys::LeftMouseButton) return FReply::Handled();
    if (P.Y >= 112 && P.Y <= 193 && P.X >= 74 && P.X < 1526)
        SelectTab(int32((P.X - 74) / TabWidth));
    else if (P.Y >= 810 && P.Y <= 887)
    {
        if (P.X > 1190 && Tab == ETab::Session) SessionAction();
        else if (P.X > 1190) Apply();
        else if (P.X > 900) Settings->Close();
        else if (Tab != ETab::Session && P.X >= 74 && P.X < 535) Dialog = EDialog::Defaults;
    }
    else if (int32 Index = RowAt(P); Index != INDEX_NONE)
    {
        Row = Index;
        if (Tab == ETab::Session) SessionAction();
        else if (Tab == ETab::Keys)
        {
            if (P.X > (Row < DreyMenu::KeyRows ? 714 : 1464)) Bind(FDreyPreferences().Keys[Row]);
            else Dialog = EDialog::Capture;
        }
        else if (Slider(Row, Draft).Value)
        {
            if (P.X >= BarStart - 15)
            {
                bDragging = true;
                Change(0, float((P.X - BarStart) / (BarEnd - BarStart)));
                return FReply::Handled().CaptureMouse(AsShared());
            }
        }
        else Change(P.X >= 1030 && P.X < 1210 ? -1 : 1);
    }
    return FReply::Handled();
}

int32 SDreySettings::OnPaint(const FPaintArgs&, const FGeometry& View, const FSlateRect&,
    FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
    using namespace DreyMenu;
    const FGeometry Page = Frame(View);
    const auto* Brush = FCoreStyle::Get().GetBrush("WhiteBrush");
    const auto Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
    const auto Ink = FLinearColor::FromSRGBColor(FColor(191,230,179));
    const auto Paper = FLinearColor::FromSRGBColor(FColor(5,13,7));
    const auto Highlight = FLinearColor::FromSRGBColor(FColor(19,40,22));
    const auto Warn = FLinearColor::FromSRGBColor(FColor(255,140,107));
    const auto White = FLinearColor::White;
    FSlateDrawElement::MakeBox(Out, Layer, View.ToPaintGeometry(), Brush, ESlateDrawEffect::None, Paper);
    auto Box = [&](float X, float Y, float W, float H, FLinearColor Tint)
    {
        FSlateDrawElement::MakeBox(Out, Layer + 1, Page.ToPaintGeometry(FVector2f(W,H),
            FSlateLayoutTransform(FVector2f(X,Y))), Brush, ESlateDrawEffect::None, Tint);
    };
    auto Text = [&](float X, float Y, const FString& S, float Height, FLinearColor Tint,
                    float Anchor = 0.f, float Limit = 1500.f)
    {
        if (S.IsEmpty()) return;
        auto Font = FCoreStyle::GetDefaultFontStyle("Mono", Height * .75f);
        FVector2f Extent(Measure->Measure(S, Font));
        if (Extent.X > Limit)
        {
            Font.Size *= Limit / Extent.X;
            Extent = FVector2f(Measure->Measure(S, Font));
        }
        FSlateDrawElement::MakeText(Out, Layer + 2, Page.ToPaintGeometry(Extent,
            FSlateLayoutTransform(FVector2f(X - Anchor * Extent.X, Y - .5f * Extent.Y))),
            S, Font, ESlateDrawEffect::None, Tint);
    };
    for (float Y : {107.f, 196.f, 804.f})
        for (float X = 74; X < 1526; X += 16) Box(X,Y,9,1.6f,Ink.CopyWithNewOpacity(.65f));
    const bool bSession = Tab == ETab::Session;
    const bool bHost = Owner.IsValid() && Owner->GetNetMode() == NM_ListenServer;
    Text(74,62,bSession ? TEXT("ORBITAL > SESSION") : TEXT("ORBITAL > SETTINGS"),30,Ink);
    const bool bMission = !Lobby.IsValid();
    FString Context = FString(bMission ? TEXT("BLACKPINE") : TEXT("LOBBY")) + Callsign;
    if (bMission) Context += bPausedByMenu ? TEXT("   /   PAUSED") : TEXT("   /   LIVE");
    Text(1526,62,Context,24,White,1);
    for (int32 I = 0; I < UE_ARRAY_COUNT(Tabs); ++I)
    {
        const bool bActive = int32(Tab) == I;
        const float X = 74 + TabWidth * I;
        if (bActive) Box(X,122,TabWidth - 12,60,Ink);
        Text(X + 20,152,FString::Printf(TEXT("%02d   %s"), I+1, Tabs[I]),28,bActive ? Paper : White);
    }
    Text(1526,227,bSession ? TEXT("[ UP / DOWN ] SELECT") : Tab == ETab::Keys ? TEXT("[ SPACE ] BIND    [ DEL ] RESET KEY") :
        TEXT("[ LEFT / RIGHT ] ADJUST"),20,Ink,1);
    const float H = Heights[int32(Tab)];
    for (int32 I = 0; I < RowCount(); ++I)
    {
        const bool bKeys = Tab == ETab::Keys;
        const float X = bKeys && I >= DreyMenu::KeyRows ? 824 : 74;
        const float W = bKeys ? 702 : 1452;
        const float Y = Top + (bKeys ? I % DreyMenu::KeyRows : I) * H;
        const bool Selected = I == Row;
        const bool Capture = Selected && Dialog == EDialog::Capture;
        if (Selected) Box(X, Y, W, H - 1, Highlight);
        Box(X, Y + H - 1, W, 1, Ink.CopyWithNewOpacity(.23f));
        const float Mid = Y + .5f * H;
        Text(X+14,Mid,FString::Printf(TEXT("%s%02d"), Selected ? TEXT("> ") : TEXT("  "), I+1),21,Ink);
        if (bSession)
        {
            const TCHAR* Action = !I ? TEXT("RESUME") : I == 1 && bMission ? TEXT("RETURN TO LOBBY") : TEXT("EXIT GAME");
            Text(X+106,Mid,Action,27,Selected ? Ink : White);
            if (Selected) Text(1490,Mid,TEXT(">"),28,Ink,1);
            continue;
        }
        const FString Name = bKeys ? FString(Draft.Action(I)).ToUpper() :
            FString(Tab == ETab::Gameplay ? Gameplay[I] : Tab == ETab::Graphics ? Graphics[I] : DreyMenu::Audio[I]);
        Text(X+106,Mid,Name,27,Selected ? Ink : White);
        const auto Bar = Slider(I, Draft);
        if (bKeys)
        {
            const FString KeyName = Capture ? TEXT("PRESS KEY") : Value(I);
            Text(X+W-78,Mid,TEXT("[ ") + KeyName + TEXT(" ]"),26,Capture ? Warn : Ink,1,316);
            Text(X+W-30,Mid,TEXT("↶"),31,Ink,.5f);
        }
        else if (Bar.Value)
        {
            const float Amount = float(*Bar.Value - Bar.Min) / (Bar.Max - Bar.Min);
            for (int32 J = 0; J < 36; ++J)
            {
                const float Step = (BarEnd - BarStart) / 36;
                Box(BarStart + Step * J, Mid - 10, Step - 3, 20,
                    J < FMath::RoundToInt(Amount * 36) ? Ink : Ink.CopyWithNewOpacity(.22f));
            }
            Text(1500,Mid,Value(I),27,Ink,1);
        }
        else
        {
            const bool bNative = Tab == ETab::Graphics && I == 1 && Video.Display.Mode == EWindowMode::WindowedFullscreen;
            Text(1285,Mid,Value(I),26,Ink,.5f,340);
            if (!bNative)
            {
                Text(1080,Mid,TEXT("<"),28,Ink);
                Text(1490,Mid,TEXT(">"),28,Ink);
            }
        }
    }

    FString Hint;
    if (bSession && bMission)
        Hint = bPausedByMenu ? TEXT("MISSION PAUSED.") : TEXT("THE MISSION CONTINUES WHILE THIS MENU IS OPEN.");
    if (Tab == ETab::Keys) Hint = TEXT("SELECT AN ACTION, THEN PRESS A KEY. ESC CANCELS.");
    if (Tab == ETab::Gameplay) Hint = Draft.bInvertY ? TEXT("MOVE THE MOUSE UP TO LOOK DOWN.") : TEXT("MOVE THE MOUSE UP TO LOOK UP.");
    if (Tab == ETab::Graphics) Hint = Row == 1 && Video.Display.Mode == EWindowMode::WindowedFullscreen ?
        TEXT("BORDERLESS USES THE DESKTOP RESOLUTION.") : TEXT("CONFIRM DISPLAY CHANGES WITHIN 15 SECONDS TO KEEP THEM.");
    if (Tab == ETab::Audio) Hint = TEXT("AMBIENCE CONTROLS RAIN, WIND, WATER AND FOREST SOUNDS.");
    if (Dialog == EDialog::None) Text(74,754,Hint,22,Ink);
    else
    {
        FString Message = Notice.IsEmpty() ? TEXT("PRESS A KEY OR MOUSE BUTTON.") : Notice;
        FString Choice;
        if (Dialog == EDialog::Return)
        {
            Message = bHost ? TEXT("END THE MISSION FOR EVERYONE AND RETURN TO LOBBY?") :
                TEXT("LEAVE THIS MISSION AND RETURN TO LOBBY?");
            Choice = TEXT("RETURN");
        }
        if (Dialog == EDialog::Quit)
        {
            Message = bHost ? TEXT("DISCONNECT YOUR CREW AND EXIT TO DESKTOP?") : TEXT("EXIT TO DESKTOP?");
            Choice = TEXT("EXIT");
        }
        if (Dialog == EDialog::Defaults)
        {
            Message = FString::Printf(TEXT("RESTORE %s DEFAULTS?"), Tabs[int32(Tab)]);
            Choice = TEXT("RESTORE");
        }
        if (Dialog == EDialog::Swap)
        {
            Message = Value(Conflict) + TEXT(" IS BOUND TO ") + FString(Draft.Action(Conflict)).ToUpper() + TEXT(".");
            Choice = TEXT("SWAP ") + Value(Conflict) + TEXT(" AND ") + Value(Row);
        }
        if (Dialog == EDialog::Display)
        {
            Message = FString::Printf(TEXT("KEEP THIS DISPLAY MODE? REVERTING IN %02d"),
                FMath::Max(0, FMath::CeilToInt32(Deadline - FPlatformTime::Seconds())));
            Choice = TEXT("KEEP");
        }
        Box(74,737,4,45,Warn);
        Text(102,759,Message,24,Warn,0,810);
        if (!Choice.IsEmpty()) Text(1280,759,TEXT("[ ENTER ] ") + Choice,23,Ink,1,345);
        Text(1526,759,TEXT("[ ESC ] CANCEL"),22,White,1);
    }
    const auto Footer = White.CopyWithNewOpacity(Dialog == EDialog::None ? 1.f : .32f);
    if (!bSession) Text(74,848,TEXT("[ R ] RESTORE DEFAULTS"),24,Footer);
    Text(1130,848,bSession ? TEXT("[ ESC ] RESUME") : TEXT("[ ESC ] CANCEL"),24,Footer,1);
    Text(1526,848,bSession ? TEXT("[ ENTER ] SELECT") : TEXT("[ ENTER ] APPLY CHANGES"),24,Dialog == EDialog::None ? Ink : Footer,1);
    return Layer + 2;
}

void UDreySettings::Open(APlayerController* PC, TSharedPtr<SWidget> ReturnFocus)
{
    if (!PC || !PC->IsLocalController() || !FSlateApplication::IsInitialized()) return;
    UWorld* World = PC->GetWorld();
    auto* State = World->GetSubsystem<UDreySettings>();
    auto* Viewport = World->GetGameViewport();
    if (!Viewport || !Viewport->Viewport || !State || State->Menu || DreyMenu::Leaving(World)) return;
    State->Menu = SNew(SDreySettings, PC, ReturnFocus);
    Viewport->AddViewportWidgetContent(State->Menu.ToSharedRef(), 50);
    PC->FlushPressedKeys();
    PC->SetShowMouseCursor(true);
    PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(State->Menu)
        .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    UE_LOG(LogTemp, Display, TEXT("Drey settings opened"));
}

bool UDreySettings::IsOpen(const APlayerController* PC)
{
    const auto* State = PC ? PC->GetWorld()->GetSubsystem<UDreySettings>() : nullptr;
    return State && State->Menu.IsValid();
}

void UDreySettings::Close()
{
    if (!Menu) return;
    TSharedPtr<SDreySettings> Closing = MoveTemp(Menu);
    Closing->Dismiss(GetWorld());
    UE_LOG(LogTemp, Display, TEXT("Drey settings closed"));
}

void UDreySettings::Deinitialize()
{
    Close();
    Super::Deinitialize();
}