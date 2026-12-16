using UnrealBuildTool;

public class Drey : ModuleRules
{
    public Drey(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "CoreOnline", "RenderCore", "RHI", "Niagara", "AIModule", "NavigationSystem" });
        PrivateDependencyModuleNames.AddRange(new[] { "OnlineSubsystem", "OnlineSubsystemUtils" });
        AddEngineThirdPartyPrivateStaticDependencies(Target, "Steamworks");
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore" });
    }
}
